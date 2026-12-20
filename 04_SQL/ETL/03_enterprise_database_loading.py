
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.3: Automated Enterprise Database Loading
# DATABASE ENGINE: SQLite
# ============================================================

from pathlib import Path
from datetime import datetime
from decimal import Decimal
import sqlite3
import hashlib
import csv
import io
import re
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

def find_project_root():

    candidates = [
        Path.cwd(),
        *Path(__file__).resolve().parents,
        Path(
            r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
        )
    ]

    for path in candidates:

        required_file = (
            path
            / "04_SQL"
            / "Schema"
            / "02_enterprise_table_schema.sql"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

SQL_DIR = ROOT / "04_SQL"

SCHEMA_DIR = SQL_DIR / "Schema"

VALIDATION_DIR = SQL_DIR / "Validation"

DATABASE_DIR = SQL_DIR / "Database"

BACKUP_DIR = DATABASE_DIR / "Backups"

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

DATABASE_PATH = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

SCHEMA_PATH = (
    SCHEMA_DIR
    / "02_enterprise_table_schema.sql"
)

BATCH_SIZE = 10000

EXPECTED_TABLES = 82

EXPECTED_RECORDS = 2270230

EXPECTED_COLUMNS = 922

EXPECTED_FOREIGN_KEYS = 98

BACKUP_DIR.mkdir(
    parents=True,
    exist_ok=True
)

VALIDATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def read_metadata(path):

    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False
    )


def is_true(value):

    return str(value).strip().lower() == "true"


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def timestamp():

    return datetime.now().isoformat(
        timespec="seconds"
    )


def calculate_sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()


def convert_value(value, sqlite_type):

    # Preserve missing values as SQL NULL.

    if value.strip() == "":
        return None

    if sqlite_type == "TEXT":

        return value

    if sqlite_type == "INTEGER":

        if not re.fullmatch(
            r"[+-]?[0-9]+",
            value.strip()
        ):

            raise ValueError(
                f"Invalid integer value: {value!r}"
            )

        number = int(value)

        if not (
            -9223372036854775808
            <= number
            <= 9223372036854775807
        ):

            raise OverflowError(
                "Integer outside SQLite signed 64-bit range."
            )

        return number

    raise ValueError(
        f"Unsupported SQLite type: {sqlite_type}"
    )


# ============================================================
# 3. LOAD VALIDATED METADATA
# ============================================================

schema_inventory = read_metadata(

    VALIDATION_DIR
    / "05_enterprise_schema_inventory.csv"
)

column_mapping = read_metadata(

    VALIDATION_DIR
    / "06_sqlite_column_type_mapping.csv"
)

relationship_register = read_metadata(

    VALIDATION_DIR
    / "07_generated_foreign_key_register.csv"
)

schema_tests = read_metadata(

    VALIDATION_DIR
    / "09_schema_validation_tests.csv"
)

manifest = read_metadata(

    QUALITY_DIR
    / "64_processed_dataset_manifest.csv"
)

if (
    len(schema_tests) != 16
    or schema_tests["Test_ID"].nunique() != 16
    or not schema_tests["Passed"].map(is_true).all()
):

    raise ValueError(
        "Stage 4.2 validation requirements not satisfied."
    )

if (
    len(schema_inventory) != EXPECTED_TABLES
    or schema_inventory["Table_Name"].nunique()
        != EXPECTED_TABLES
):

    raise ValueError(
        "Enterprise schema inventory is incomplete."
    )

if (
    len(column_mapping) != EXPECTED_COLUMNS
    or column_mapping.duplicated(
        ["Table_Name", "Column_Name"]
    ).any()
):

    raise ValueError(
        "Invalid column mapping inventory."
    )

if len(relationship_register) != EXPECTED_FOREIGN_KEYS:

    raise ValueError(
        "Unexpected foreign-key definition count."
    )

if (
    len(manifest) != EXPECTED_TABLES
    or manifest["Table_Name"].nunique()
        != EXPECTED_TABLES
):

    raise ValueError(
        "Invalid processed dataset manifest."
    )

if manifest["Record_Count"].astype(int).sum() != EXPECTED_RECORDS:

    raise ValueError(
        "Expected record totals do not reconcile."
    )

if manifest["Column_Count"].astype(int).sum() != EXPECTED_COLUMNS:

    raise ValueError(
        "Expected column totals do not reconcile."
    )

schema_inventory["Creation_Order"] = (
    schema_inventory["Creation_Order"].astype(int)
)

schema_inventory = schema_inventory.sort_values(
    "Creation_Order"
)

table_order = schema_inventory[
    "Table_Name"
].tolist()

expected_table_names = set(table_order)

if (
    set(manifest["Table_Name"]) != expected_table_names
    or set(column_mapping["Table_Name"])
        != expected_table_names
):

    raise ValueError(
        "Metadata table coverage does not reconcile."
    )

if schema_inventory["Creation_Order"].tolist() != list(
    range(1, EXPECTED_TABLES + 1)
):

    raise ValueError(
        "Invalid table creation order."
    )

manifest_lookup = manifest.set_index(
    "Table_Name"
)

relationship_columns = [

    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

expected_relationships = set(

    relationship_register[
        relationship_columns
    ].itertuples(
        index=False,
        name=None
    )
)

if len(expected_relationships) != EXPECTED_FOREIGN_KEYS:

    raise ValueError(
        "Duplicate foreign-key definitions."
    )

positions = {
    table: position
    for position, table in enumerate(table_order)
}

for parent, parent_key, child, child_key in expected_relationships:

    if positions[parent] >= positions[child]:

        raise ValueError(
            f"Invalid parent-first loading order: {parent} -> {child}"
        )


# ============================================================
# 4. VERIFY SOURCE FILE INTEGRITY
# ============================================================

print("=" * 75)
print("ENTERPRISE DATABASE CREATION AND LOADING")
print("=" * 75)

source_files = {

    file.stem: file

    for file in PROCESSED_DIR.glob("*.csv")
}

if set(source_files) != expected_table_names:

    raise ValueError(
        "Processed source files do not match the schema."
    )

source_integrity_records = []

print("\nVerifying processed source fingerprints...")

for table in table_order:

    source_path = source_files[table]

    expected_hash = manifest_lookup.loc[
        table,
        "Processed_SHA256"
    ]

    actual_hash = calculate_sha256(
        source_path
    )

    verified = actual_hash == expected_hash

    source_integrity_records.append({

        "Table_Name": table,

        "Source_File": source_path.name,

        "Expected_SHA256": expected_hash,

        "Actual_SHA256_Before": actual_hash,

        "Integrity_Verified_Before": verified

    })

    if not verified:

        raise ValueError(
            f"Source fingerprint mismatch: {table}"
        )

print("All 82 source fingerprints verified.")


# ============================================================
# 5. EXTRACT GENERATED SQL TABLE DEFINITIONS
# ============================================================

schema_content = SCHEMA_PATH.read_text(
    encoding="utf-8-sig"
)

schema_statements = []

statement_buffer = ""

for line in schema_content.splitlines(
    keepends=True
):

    if line.lstrip().startswith("--"):
        continue

    statement_buffer += line

    if sqlite3.complete_statement(
        statement_buffer
    ):

        statement = statement_buffer.strip()

        statement_buffer = ""

        upper_statement = statement.upper()

        if upper_statement.startswith(
            "CREATE TABLE "
        ):

            schema_statements.append(
                statement
            )

        elif upper_statement in {

            "PRAGMA FOREIGN_KEYS = ON;",

            "BEGIN TRANSACTION;",

            "COMMIT;"

        }:

            # Transaction control will be handled
            # explicitly by this Python script.

            continue

        else:

            raise ValueError(
                f"Unexpected schema statement: {statement[:100]}"
            )

if statement_buffer.strip():

    raise ValueError(
        "Incomplete SQL schema statement."
    )

if len(schema_statements) != EXPECTED_TABLES:

    raise ValueError(
        "Expected 82 CREATE TABLE statements."
    )


# ============================================================
# 6. CONNECT TO EXISTING DATABASE
# ============================================================

if not DATABASE_PATH.is_file():

    raise FileNotFoundError(
        "Stage 4.1 database does not exist."
    )

connection = sqlite3.connect(

    DATABASE_PATH,

    timeout=60,

    isolation_level=None
)

connection.execute(
    "PRAGMA foreign_keys = ON;"
)

if connection.execute(
    "PRAGMA foreign_keys;"
).fetchone()[0] != 1:

    connection.close()

    raise RuntimeError(
        "Foreign-key enforcement could not be enabled."
    )

load_records = []

reconciliation_records = []

validation_tests = []

exceptions = []

backup_path = None

load_committed = False

active_table = None

started_at = timestamp()


def add_test(test_id, description, passed):

    validation_tests.append({

        "Test_ID": test_id,

        "Validation_Test": description,

        "Passed": bool(passed),

        "Status": "Passed" if passed else "Failed"

    })


# ============================================================
# 7. VERIFY DATABASE AND CREATE BACKUP
# ============================================================

try:

    existing_tables = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%';
        """)

    }

    required_audit_tables = {

        "audit_project_metadata",

        "audit_data_loading",

        "audit_database_validation"

    }

    if existing_tables != required_audit_tables:

        raise RuntimeError(
            "Expected only the three existing audit tables. "
            "Do not rerun this script on an already loaded database."
        )

    if connection.execute(
        "PRAGMA integrity_check;"
    ).fetchall() != [("ok",)]:

        raise RuntimeError(
            "Existing database integrity check failed."
        )

    metadata = connection.execute("""
        SELECT
            project_name,
            expected_tables,
            expected_records,
            expected_columns
        FROM audit_project_metadata
        WHERE metadata_id = 1;
    """).fetchone()

    if metadata != (

        "Enterprise Business Health Intelligence",

        EXPECTED_TABLES,

        EXPECTED_RECORDS,

        EXPECTED_COLUMNS

    ):

        raise RuntimeError(
            "Existing database metadata does not match the project."
        )

    backup_path = (

        BACKUP_DIR

        / (
            "enterprise_business_health_before_loading_"
            + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            + ".db"
        )
    )

    backup_connection = sqlite3.connect(
        backup_path
    )

    try:

        connection.backup(
            backup_connection
        )

        if backup_connection.execute(
            "PRAGMA integrity_check;"
        ).fetchall() != [("ok",)]:

            raise RuntimeError(
                "Database backup integrity check failed."
            )

    finally:

        backup_connection.close()

    print("\nDatabase backup created:")
    print(backup_path)

    connection.execute(
        "BEGIN IMMEDIATE;"
    )


    # ========================================================
    # 8. CREATE ENTERPRISE TABLES
    # ========================================================

    print("\nCreating 82 enterprise tables...")

    for statement in schema_statements:

        connection.execute(
            statement
        )

    created_tables = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%';
        """)

    }

    if created_tables != (
        expected_table_names | required_audit_tables
    ):

        raise RuntimeError(
            "Created database table inventory does not reconcile."
        )

    actual_columns = 0

    actual_primary_keys = 0

    actual_relationships = set()

    for table in table_order:

        info = connection.execute(

            f"PRAGMA table_info("
            f"{quote_identifier(table)});"

        ).fetchall()

        mapping = column_mapping[
            column_mapping["Table_Name"] == table
        ].copy()

        mapping["Column_Position"] = (
            mapping["Column_Position"].astype(int)
        )

        mapping = mapping.sort_values(
            "Column_Position"
        )

        actual_definition = [

            (
                row[1],
                row[2],
                bool(row[3]),
                bool(row[5])
            )

            for row in info
        ]

        expected_definition = [

            (
                row.Column_Name,
                row.SQLite_Type,
                is_true(row.Not_Null_Enforced),
                is_true(row.Primary_Key)
            )

            for row in mapping.itertuples(index=False)
        ]

        if actual_definition != expected_definition:

            raise RuntimeError(
                f"Schema definition mismatch: {table}"
            )

        actual_columns += len(info)

        actual_primary_keys += sum(
            row[5] > 0
            for row in info
        )

        foreign_keys = connection.execute(

            f"PRAGMA foreign_key_list("
            f"{quote_identifier(table)});"

        ).fetchall()

        for fk in foreign_keys:

            actual_relationships.add(
                (fk[2], fk[4], table, fk[3])
            )

    if actual_columns != EXPECTED_COLUMNS:

        raise RuntimeError(
            "Created column count does not reconcile."
        )

    if actual_primary_keys != EXPECTED_TABLES:

        raise RuntimeError(
            "Created primary-key count does not reconcile."
        )

    if actual_relationships != expected_relationships:

        raise RuntimeError(
            "Created foreign-key definitions do not reconcile."
        )

    print("Enterprise table creation successful.")


    # ========================================================
    # 9. LOAD ALL ENTERPRISE RECORDS
    # ========================================================

    print("\nLoading enterprise records...\n")

    total_loaded = 0

    total_missing = 0

    total_integer_values = 0

    total_decimal_values = 0

    for position, table in enumerate(
        table_order,
        start=1
    ):

        active_table = table

        load_started = timestamp()

        source_path = source_files[table]

        expected_rows = int(
            manifest_lookup.loc[
                table,
                "Record_Count"
            ]
        )

        expected_columns = int(
            manifest_lookup.loc[
                table,
                "Column_Count"
            ]
        )

        expected_missing = int(
            manifest_lookup.loc[
                table,
                "Missing_Cells"
            ]
        )

        mapping = column_mapping[
            column_mapping["Table_Name"] == table
        ].copy()

        mapping["Column_Position"] = (
            mapping["Column_Position"].astype(int)
        )

        mapping = mapping.sort_values(
            "Column_Position"
        )

        columns = mapping[
            "Column_Name"
        ].tolist()

        sqlite_types = mapping[
            "SQLite_Type"
        ].tolist()

        decimal_positions = [

            i

            for i, value in enumerate(
                mapping["Validated_Source_Type"]
            )

            if value.upper().startswith(
                ("DECIMAL", "NUMERIC")
            )
        ]

        primary_keys = mapping.loc[

            mapping["Primary_Key"].map(is_true),

            "Column_Name"

        ].tolist()

        if len(primary_keys) != 1:

            raise ValueError(
                f"Invalid primary-key mapping: {table}"
            )

        pk = primary_keys[0]

        pk_position = columns.index(pk)

        # Read one source table at a time.
        # Verify the exact bytes being loaded.

        source_bytes = source_path.read_bytes()

        if hashlib.sha256(
            source_bytes
        ).hexdigest() != manifest_lookup.loc[
            table,
            "Processed_SHA256"
        ]:

            raise RuntimeError(
                f"Source changed before loading: {table}"
            )

        try:

            source_text = source_bytes.decode(
                "utf-8-sig"
            )

            encoding_used = "utf-8-sig"

        except UnicodeDecodeError:

            source_text = source_bytes.decode(
                "cp1252"
            )

            encoding_used = "cp1252"

        del source_bytes

        reader = csv.reader(

            io.StringIO(
                source_text,
                newline=""
            ),

            strict=True
        )

        header = next(reader)

        if header != columns:

            raise ValueError(
                f"Source column order mismatch: {table}"
            )

        if len(header) != expected_columns:

            raise ValueError(
                f"Source column count mismatch: {table}"
            )

        quoted_columns = ", ".join(

            quote_identifier(column)

            for column in columns
        )

        placeholders = ", ".join(
            ["?"] * len(columns)
        )

        insert_sql = (

            f"INSERT INTO {quote_identifier(table)} "

            f"({quoted_columns}) "

            f"VALUES ({placeholders});"

        )

        batch = []

        loaded_rows = 0

        missing_cells = 0

        integer_values = 0

        decimal_values = 0

        for source_row in reader:

            # Match the earlier CSV parser's treatment
            # of completely blank physical records.

            if not source_row:
                continue

            if len(source_row) != len(columns):

                raise ValueError(
                    f"Invalid source row width in {table}, "
                    f"CSV line {reader.line_num}"
                )

            converted = tuple(

                convert_value(value, target_type)

                for value, target_type in zip(
                    source_row,
                    sqlite_types
                )
            )

            if converted[pk_position] is None:

                raise ValueError(
                    f"Missing primary key in {table}, "
                    f"CSV line {reader.line_num}"
                )

            missing_cells += sum(

                value is None

                for value in converted
            )

            integer_values += sum(

                isinstance(value, int)

                for value in converted
            )

            for decimal_position in decimal_positions:

                value = converted[
                    decimal_position
                ]

                if value is not None:

                    if not Decimal(value).is_finite():

                        raise ValueError(
                            f"Invalid decimal value in {table}"
                        )

                    decimal_values += 1

            batch.append(
                converted
            )

            if len(batch) >= BATCH_SIZE:

                connection.executemany(

                    insert_sql,

                    batch
                )

                loaded_rows += len(batch)

                batch.clear()

        if batch:

            connection.executemany(

                insert_sql,

                batch
            )

            loaded_rows += len(batch)

            batch.clear()

        del reader
        del source_text


        # ====================================================
        # 10. RECONCILE EACH LOADED TABLE
        # ====================================================

        quoted_table = quote_identifier(
            table
        )

        database_rows = connection.execute(

            f"SELECT COUNT(*) "
            f"FROM {quoted_table};"

        ).fetchone()[0]

        database_columns = len(

            connection.execute(

                f"PRAGMA table_info({quoted_table});"

            ).fetchall()
        )

        null_expression = " + ".join(

            f"COALESCE(SUM("
            f"{quote_identifier(column)} IS NULL"
            f"), 0)"

            for column in columns
        )

        database_missing = connection.execute(

            f"SELECT {null_expression} "
            f"FROM {quoted_table};"

        ).fetchone()[0]

        quoted_pk = quote_identifier(pk)

        missing_primary_keys = connection.execute(

            f"SELECT COUNT(*) "
            f"FROM {quoted_table} "
            f"WHERE {quoted_pk} IS NULL;"

        ).fetchone()[0]

        distinct_primary_keys = connection.execute(

            f"SELECT COUNT(DISTINCT {quoted_pk}) "
            f"FROM {quoted_table};"

        ).fetchone()[0]

        row_count_passed = (

            expected_rows

            == loaded_rows

            == database_rows
        )

        column_count_passed = (

            expected_columns

            == database_columns
        )

        missing_count_passed = (

            expected_missing

            == missing_cells

            == database_missing
        )

        primary_key_passed = (

            missing_primary_keys == 0

            and distinct_primary_keys == database_rows
        )

        table_passed = all([

            row_count_passed,

            column_count_passed,

            missing_count_passed,

            primary_key_passed

        ])

        reconciliation_records.append({

            "Table_Name": table,

            "Expected_Records": expected_rows,

            "Loaded_Records": database_rows,

            "Expected_Columns": expected_columns,

            "Database_Columns": database_columns,

            "Expected_Missing_Cells": expected_missing,

            "Database_NULL_Cells": database_missing,

            "Missing_Primary_Keys": missing_primary_keys,

            "Distinct_Primary_Keys": distinct_primary_keys,

            "Row_Count_Passed": row_count_passed,

            "Column_Count_Passed": column_count_passed,

            "Missing_Count_Passed": missing_count_passed,

            "Primary_Key_Passed": primary_key_passed,

            "Table_Reconciliation_Passed": table_passed

        })

        if not table_passed:

            raise RuntimeError(
                f"Table reconciliation failed: {table}"
            )

        total_loaded += database_rows

        total_missing += database_missing

        total_integer_values += integer_values

        total_decimal_values += decimal_values

        load_completed = timestamp()

        load_records.append({

            "Loading_Order": position,

            "Table_Name": table,

            "Source_File": source_path.name,

            "Encoding": encoding_used,

            "Expected_Records": expected_rows,

            "Loaded_Records": database_rows,

            "Integer_Values_Converted": integer_values,

            "Decimal_Values_Loaded_As_Text": decimal_values,

            "Missing_Cells_Loaded_As_NULL": missing_cells,

            "Load_Started_At": load_started,

            "Load_Completed_At": load_completed,

            "Load_Status": "Validated - pending commit"

        })

        connection.execute(
            """
            INSERT INTO audit_data_loading (

                table_name,
                source_file,
                expected_records,
                loaded_records,
                load_started_at,
                load_completed_at,
                load_status,
                error_message

            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (

                table,

                source_path.name,

                expected_rows,

                database_rows,

                load_started,

                load_completed,

                "Loaded",

                None

            )
        )

        print(

            f"[{position:02d}/82] "

            f"{table:<35} "

            f"{database_rows:>10,} records | Passed"

        )


    # ========================================================
    # 11. FINAL DATABASE VALIDATION
    # ========================================================

    active_table = None

    print("\nPerforming final database validation...")

    foreign_key_violations = connection.execute(

        "PRAGMA foreign_key_check;"

    ).fetchall()

    integrity_passed = (

        connection.execute(
            "PRAGMA integrity_check;"
        ).fetchall()

        == [("ok",)]
    )

    source_integrity_after = True

    for record in source_integrity_records:

        table = record["Table_Name"]

        current_hash = calculate_sha256(
            source_files[table]
        )

        verified = (

            current_hash

            == record["Expected_SHA256"]
        )

        record["Actual_SHA256_After"] = current_hash

        record["Integrity_Verified_After"] = verified

        source_integrity_after = (

            source_integrity_after

            and verified
        )

    reconciliation_df = pd.DataFrame(
        reconciliation_records
    )

    expected_missing_total = int(

        manifest["Missing_Cells"]
        .astype(int)
        .sum()
    )

    add_test(

        "LD001",

        "Processed source fingerprints verified before loading",

        all(
            row["Integrity_Verified_Before"]
            for row in source_integrity_records
        )
    )

    add_test(

        "LD002",

        "Existing database backup created",

        backup_path.is_file()
    )

    add_test(

        "LD003",

        "All enterprise tables created",

        len(created_tables - required_audit_tables)
        == EXPECTED_TABLES
    )

    add_test(

        "LD004",

        "Enterprise column definitions reconciled",

        actual_columns == EXPECTED_COLUMNS
    )

    add_test(

        "LD005",

        "Primary-key definitions reconciled",

        actual_primary_keys == EXPECTED_TABLES
    )

    add_test(

        "LD006",

        "Foreign-key definitions reconciled",

        actual_relationships == expected_relationships
    )

    add_test(

        "LD007",

        "All enterprise tables loaded",

        len(load_records) == EXPECTED_TABLES
    )

    add_test(

        "LD008",

        "Enterprise record count reconciled",

        total_loaded == EXPECTED_RECORDS
    )

    add_test(

        "LD009",

        "All table-level row counts reconciled",

        reconciliation_df["Row_Count_Passed"].all()
    )

    add_test(

        "LD010",

        "All table-level column counts reconciled",

        reconciliation_df["Column_Count_Passed"].all()
    )

    add_test(

        "LD011",

        "All table-level missing counts reconciled",

        reconciliation_df["Missing_Count_Passed"].all()
    )

    add_test(

        "LD012",

        "Enterprise missing-value totals reconciled",

        total_missing == expected_missing_total
    )

    add_test(

        "LD013",

        "All primary-key values validated",

        reconciliation_df["Primary_Key_Passed"].all()
    )

    add_test(

        "LD014",

        "No foreign-key violations",

        len(foreign_key_violations) == 0
    )

    add_test(

        "LD015",

        "Database integrity check passed",

        integrity_passed
    )

    add_test(

        "LD016",

        "Processed source fingerprints preserved after loading",

        source_integrity_after
    )

    add_test(

        "LD017",

        "All enterprise table reconciliations passed",

        reconciliation_df[
            "Table_Reconciliation_Passed"
        ].all()
    )

    add_test(

        "LD018",

        "Total database table count reconciled",

        len(created_tables) == 85
    )

    test_df = pd.DataFrame(
        validation_tests
    )

    if not test_df["Passed"].all():

        raise RuntimeError(
            "Final database loading validation failed."
        )


    # ========================================================
    # 12. RECORD AUDIT RESULTS AND COMMIT
    # ========================================================

    connection.executemany(
        """
        INSERT INTO audit_database_validation (

            validation_stage,
            validation_test,
            expected_result,
            actual_result,
            validation_status

        )
        VALUES (?, ?, ?, ?, ?);
        """,
        [

            (
                "Stage 4.3",
                row.Validation_Test,
                "Passed",
                row.Status,
                row.Status
            )

            for row in test_df.itertuples(index=False)

        ]
    )

    connection.execute("""
        UPDATE audit_project_metadata
        SET project_status =
            'Stage 4.3 completed - enterprise data loaded'
        WHERE metadata_id = 1;
    """)

    connection.commit()

    load_committed = True

    for record in load_records:

        record["Load_Status"] = "Committed"

    print("\nEnterprise database transaction committed.")


except Exception as error:

    if connection.in_transaction:

        connection.rollback()

    exceptions.append({

        "Table_Name": active_table or "",

        "Error_Type": type(error).__name__,

        "Error_Message": str(error),

        "Recorded_At": timestamp()

    })

    for record in load_records:

        record["Load_Status"] = "Rolled back"

    print("\nDATABASE LOADING FAILED")

    print(str(error))

    print("Uncommitted database changes rolled back.")


finally:

    connection.close()


# ============================================================
# 13. EXPORT VALIDATION REPORTS
# ============================================================

source_df = pd.DataFrame(
    source_integrity_records
)

loading_df = pd.DataFrame(
    load_records
)

reconciliation_df = pd.DataFrame(
    reconciliation_records
)

test_df = pd.DataFrame(

    validation_tests,

    columns=[
        "Test_ID",
        "Validation_Test",
        "Passed",
        "Status"
    ]
)

exception_df = pd.DataFrame(

    exceptions,

    columns=[
        "Table_Name",
        "Error_Type",
        "Error_Message",
        "Recorded_At"
    ]
)

source_df.to_csv(

    VALIDATION_DIR
    / "11_loading_source_integrity.csv",

    index=False
)

loading_df.to_csv(

    VALIDATION_DIR
    / "12_enterprise_data_loading_log.csv",

    index=False
)

reconciliation_df.to_csv(

    VALIDATION_DIR
    / "13_database_table_reconciliation.csv",

    index=False
)

test_df.to_csv(

    VALIDATION_DIR
    / "14_database_loading_validation_tests.csv",

    index=False
)

exception_df.to_csv(

    VALIDATION_DIR
    / "15_database_loading_exceptions.csv",

    index=False
)


# ============================================================
# 14. GENERATE FINAL LOADING SUMMARY
# ============================================================

committed_tables = (

    len(load_records)

    if load_committed

    else 0
)

committed_records = (

    sum(
        record["Loaded_Records"]
        for record in load_records
    )

    if load_committed

    else 0
)

committed_missing = (

    sum(
        record["Missing_Cells_Loaded_As_NULL"]
        for record in load_records
    )

    if load_committed

    else 0
)

tests_passed = (

    int(test_df["Passed"].sum())

    if not test_df.empty

    else 0
)

tests_failed = len(test_df) - tests_passed

summary = f"""
ENTERPRISE DATABASE LOADING SUMMARY
===================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence
Stage: 4.3
Database engine: SQLite
Database: {DATABASE_PATH.name}
Started: {started_at}
Completed: {timestamp()}

SOURCE DATA
-----------
Expected source files: 82
Available source files: {len(source_files)}
Source fingerprints verified before loading: {
    sum(
        row["Integrity_Verified_Before"]
        for row in source_integrity_records
    )
}

DATABASE IMPLEMENTATION
-----------------------
Expected enterprise tables: 82
Committed enterprise tables: {committed_tables}
Expected enterprise records: 2270230
Committed enterprise records: {committed_records}
Expected enterprise columns: 922
Committed enterprise columns: {
    922 if load_committed else 0
}
Committed primary-key definitions: {
    82 if load_committed else 0
}
Committed foreign-key definitions: {
    98 if load_committed else 0
}
Committed SQL NULL cells: {committed_missing}

DATABASE VALIDATION
-------------------
Tests assessed: {len(test_df)}
Tests passed: {tests_passed}
Tests failed: {tests_failed}
Loading exceptions: {len(exceptions)}

Transaction committed:
{load_committed}

Database ready for further validation:
{load_committed}

DATABASE FILE
-------------
Database size (MB): {DATABASE_PATH.stat().st_size / (1024 ** 2):.2f}

Backup file:
{backup_path}

DETAILED VALIDATION RESULTS
---------------------------
{test_df.to_string(index=False)}

LOADING EXCEPTIONS
------------------
{
    exception_df.to_string(index=False)
    if not exception_df.empty
    else "None"
}

IMPLEMENTATION NOTES
--------------------
1. Enterprise tables were generated from the validated schema.
2. Data loading followed parent-first dependency order.
3. Foreign-key enforcement was enabled during loading.
4. Decimal representations were loaded as text.
5. Validated integer values were converted to SQLite integers.
6. Blank source values were represented as SQL NULL.
7. No automatic record deletion or imputation was performed.
8. The database transaction was committed only after validation.
9. Financial arithmetic and independent cell-level reconciliation
   remain subsequent validation requirements.
10. The 103 excluded relationships were not automatically enforced.
"""

summary += (

    "\nStage 4.3 completed successfully.\n"

    if load_committed

    else "\nStage 4.3 requires further review.\n"
)

summary_path = (

    VALIDATION_DIR

    / "16_enterprise_database_loading_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("Validation reports:", VALIDATION_DIR)

if not load_committed:

    raise SystemExit(1)
