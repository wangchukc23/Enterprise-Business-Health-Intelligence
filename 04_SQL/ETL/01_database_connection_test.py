
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.1: SQLite Database Architecture Validation
# ============================================================

from pathlib import Path
from datetime import datetime
from decimal import Decimal
import sqlite3
import hashlib
import pandas as pd


# ============================================================
# 1. PROJECT DIRECTORY CONFIGURATION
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
            / "02_Data"
            / "Data_Quality_Reports"
            / "91_final_data_quality_certification.txt"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

DATABASE_PATH = (
    ROOT
    / "04_SQL"
    / "Database"
    / "enterprise_business_health.db"
)

VALIDATION_DIR = (
    ROOT / "04_SQL" / "Validation"
)

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

VALIDATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)

if not DATABASE_PATH.is_file():

    raise FileNotFoundError(
        "Create the database in DB Browser first."
    )


# ============================================================
# 2. CONNECT TO SQLITE
# ============================================================

print("=" * 70)
print("SQLITE ENTERPRISE DATABASE VALIDATION")
print("=" * 70)

print("Database:", DATABASE_PATH)

connection = sqlite3.connect(
    DATABASE_PATH,
    timeout=30
)

tests = []


def add_test(test_id, description, passed):

    tests.append({
        "Test_ID": test_id,
        "Validation_Test": description,
        "Passed": bool(passed),
        "Status": "Passed" if passed else "Failed"
    })


try:

    connection.execute(
        "PRAGMA foreign_keys = ON;"
    )

    # ========================================================
    # 3. DATABASE ENVIRONMENT
    # ========================================================

    sqlite_version = connection.execute(
        "SELECT sqlite_version();"
    ).fetchone()[0]

    encoding = connection.execute(
        "PRAGMA encoding;"
    ).fetchone()[0]

    foreign_keys_enabled = connection.execute(
        "PRAGMA foreign_keys;"
    ).fetchone()[0] == 1

    integrity_result = connection.execute(
        "PRAGMA integrity_check;"
    ).fetchall()

    database_integrity_passed = (
        integrity_result == [("ok",)]
    )

    version_tuple = tuple(
        int(part)
        for part in sqlite_version.split(".")
    )

    modern_sql_supported = (
        version_tuple >= (3, 25, 0)
    )

    print("\nSQLite version:", sqlite_version)
    print("Database encoding:", encoding)
    print("Foreign keys enabled:", foreign_keys_enabled)
    print("Database integrity:", integrity_result)

    add_test(
        "DB001",
        "Database connection",
        True
    )

    add_test(
        "DB002",
        "SQLite window-function version support",
        modern_sql_supported
    )

    add_test(
        "DB003",
        "UTF-8 encoding",
        encoding.upper() == "UTF-8"
    )

    add_test(
        "DB004",
        "Database integrity",
        database_integrity_passed
    )

    add_test(
        "DB005",
        "Foreign-key enforcement enabled",
        foreign_keys_enabled
    )


    # ========================================================
    # 4. VERIFY DATABASE ARCHITECTURE
    # ========================================================

    inventory = pd.read_sql_query(
        """
        SELECT
            name AS Object_Name,
            type AS Object_Type,
            tbl_name AS Associated_Table
        FROM sqlite_master
        WHERE name NOT LIKE 'sqlite_%'
        ORDER BY type, name;
        """,
        connection
    )

    required_tables = {
        "audit_project_metadata",
        "audit_data_loading",
        "audit_database_validation"
    }

    available_tables = set(
        inventory.loc[
            inventory["Object_Type"] == "table",
            "Object_Name"
        ]
    )

    audit_tables_verified = (
        required_tables.issubset(
            available_tables
        )
    )

    add_test(
        "DB006",
        "Required audit tables available",
        audit_tables_verified
    )

    metadata_verified = False

    if "audit_project_metadata" in available_tables:

        metadata = pd.read_sql_query(
            """
            SELECT *
            FROM audit_project_metadata
            WHERE metadata_id = 1;
            """,
            connection
        )

        metadata_verified = (
            len(metadata) == 1
            and metadata.iloc[0]["project_name"]
                == "Enterprise Business Health Intelligence"
            and metadata.iloc[0]["expected_tables"] == 82
            and metadata.iloc[0]["expected_records"] == 2270230
            and metadata.iloc[0]["expected_columns"] == 922
        )

    add_test(
        "DB007",
        "Project metadata verified",
        metadata_verified
    )


    # ========================================================
    # 5. TEST EXACT NUMERIC AND IDENTIFIER STORAGE
    # ========================================================

    connection.execute(
        "SAVEPOINT capability_tests;"
    )

    try:

        connection.execute("""
            CREATE TEMP TABLE precision_test (

                identifier TEXT PRIMARY KEY NOT NULL,

                exact_decimal TEXT NOT NULL,

                integer_value INTEGER,

                date_value TEXT,

                timestamp_value TEXT,

                missing_value TEXT

            );
        """)

        original_decimal = "1234567890123456.1234"

        connection.execute(
            """
            INSERT INTO precision_test
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                "000123",
                original_decimal,
                9223372036854775807,
                "2026-12-08",
                "2026-12-08 10:30:00",
                None
            )
        )

        result = connection.execute("""
            SELECT
                identifier,
                exact_decimal,
                integer_value,
                date_value,
                timestamp_value,
                missing_value
            FROM precision_test;
        """).fetchone()

        identifier_passed = (
            result[0] == "000123"
        )

        decimal_passed = (
            result[1] == original_decimal
            and Decimal(result[1])
                == Decimal(original_decimal)
        )

        integer_passed = (
            result[2] == 9223372036854775807
        )

        temporal_passed = (
            result[3] == "2026-12-08"
            and result[4] == "2026-12-08 10:30:00"
        )

        null_passed = (
            result[5] is None
        )

        add_test(
            "DB008",
            "Identifier leading-zero preservation",
            identifier_passed
        )

        add_test(
            "DB009",
            "Exact decimal text preservation",
            decimal_passed
        )

        add_test(
            "DB010",
            "64-bit integer preservation",
            integer_passed
        )

        add_test(
            "DB011",
            "ISO temporal text preservation",
            temporal_passed
        )

        add_test(
            "DB012",
            "NULL value preservation",
            null_passed
        )


        # ====================================================
        # 6. TEST RELATIONAL CONSTRAINTS
        # ====================================================

        connection.execute("""
            CREATE TEMP TABLE parent_test (
                parent_id TEXT PRIMARY KEY NOT NULL
            );
        """)

        connection.execute("""
            CREATE TEMP TABLE child_test (

                child_id TEXT PRIMARY KEY NOT NULL,

                parent_id TEXT,

                FOREIGN KEY (parent_id)
                    REFERENCES parent_test(parent_id)

            );
        """)

        connection.execute("""
            INSERT INTO parent_test
            VALUES ('0001');
        """)

        connection.execute("""
            INSERT INTO child_test
            VALUES ('0002', '0001');
        """)

        join_count = connection.execute("""
            SELECT COUNT(*)
            FROM child_test AS c
            INNER JOIN parent_test AS p
                ON c.parent_id = p.parent_id;
        """).fetchone()[0]

        add_test(
            "DB013",
            "Valid relational join",
            join_count == 1
        )

        invalid_fk_rejected = False

        try:

            connection.execute("""
                INSERT INTO child_test
                VALUES ('0003', '9999');
            """)

        except sqlite3.IntegrityError:

            invalid_fk_rejected = True

        add_test(
            "DB014",
            "Invalid foreign key rejected",
            invalid_fk_rejected
        )

        duplicate_pk_rejected = False

        try:

            connection.execute("""
                INSERT INTO parent_test
                VALUES ('0001');
            """)

        except sqlite3.IntegrityError:

            duplicate_pk_rejected = True

        add_test(
            "DB015",
            "Duplicate primary key rejected",
            duplicate_pk_rejected
        )


        # ====================================================
        # 7. TEST ADVANCED ANALYTICAL SQL
        # ====================================================

        cte_result = connection.execute("""
            WITH sample_data AS (
                SELECT 100 AS amount
                UNION ALL
                SELECT 200
                UNION ALL
                SELECT 300
            )
            SELECT SUM(amount)
            FROM sample_data;
        """).fetchone()[0]

        add_test(
            "DB016",
            "Common Table Expression support",
            cte_result == 600
        )

        window_result = connection.execute("""
            WITH sample_data AS (
                SELECT 100 AS amount
                UNION ALL
                SELECT 200
                UNION ALL
                SELECT 300
            )
            SELECT
                amount,
                SUM(amount) OVER (
                    ORDER BY amount
                    ROWS BETWEEN UNBOUNDED PRECEDING
                    AND CURRENT ROW
                ) AS running_total
            FROM sample_data
            ORDER BY amount;
        """).fetchall()

        add_test(
            "DB017",
            "Analytical window-function support",
            window_result == [
                (100, 100),
                (200, 300),
                (300, 600)
            ]
        )

    finally:

        connection.execute(
            "ROLLBACK TO capability_tests;"
        )

        connection.execute(
            "RELEASE capability_tests;"
        )


    # ========================================================
    # 8. VERIFY PROCESSED SOURCE DATA
    # ========================================================

    manifest = pd.read_csv(
        QUALITY_DIR
        / "64_processed_dataset_manifest.csv",
        keep_default_na=False
    )

    processed_files = {
        file.stem: file
        for file in PROCESSED_DIR.glob("*.csv")
    }

    expected_tables = set(
        manifest["Table_Name"]
    )

    source_files_available = (
        len(manifest) == 82
        and len(expected_tables) == 82
        and set(processed_files) == expected_tables
    )

    add_test(
        "DB018",
        "All expected processed datasets available",
        source_files_available
    )


    def calculate_sha256(file_path):

        digest = hashlib.sha256()

        with open(file_path, "rb") as file:

            for block in iter(
                lambda: file.read(1024 * 1024),
                b""
            ):

                digest.update(block)

        return digest.hexdigest()


    verified_files = 0

    if source_files_available:

        for row in manifest.itertuples(index=False):

            current_hash = calculate_sha256(
                processed_files[row.Table_Name]
            )

            if current_hash == row.Processed_SHA256:

                verified_files += 1

    add_test(
        "DB019",
        "Processed source fingerprints preserved",
        verified_files == 82
    )


    # ========================================================
    # 9. CONSOLIDATE VALIDATION RESULTS
    # ========================================================

    test_df = pd.DataFrame(tests)

    tests_passed = int(
        test_df["Passed"].sum()
    )

    tests_failed = (
        len(test_df) - tests_passed
    )

    architecture_ready = bool(
        test_df["Passed"].all()
    )


    # ========================================================
    # 10. RECORD DATABASE AUDIT RESULTS
    # ========================================================

    if audit_tables_verified:

        audit_records = [

            (
                "Stage 4.1",
                row.Validation_Test,
                "Passed",
                row.Status,
                row.Status
            )

            for row in test_df.itertuples(index=False)
        ]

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
            audit_records
        )

        connection.execute(
            """
            UPDATE audit_project_metadata
            SET project_status = ?
            WHERE metadata_id = 1;
            """,
            (
                "Stage 4.1 completed"
                if architecture_ready
                else "Stage 4.1 requires review",
            )
        )

        connection.commit()


    # ========================================================
    # 11. EXPORT DATABASE VALIDATION REPORTS
    # ========================================================

    environment_df = pd.DataFrame([{

        "Database_Engine": "SQLite",

        "SQLite_Version": sqlite_version,

        "Database_Name": DATABASE_PATH.name,

        "Encoding": encoding,

        "Foreign_Keys_Enabled": foreign_keys_enabled,

        "Database_Integrity_Passed":
            database_integrity_passed

    }])

    environment_df.to_csv(
        VALIDATION_DIR
        / "01_database_environment.csv",
        index=False
    )

    inventory.to_csv(
        VALIDATION_DIR
        / "02_database_object_inventory.csv",
        index=False
    )

    test_df.to_csv(
        VALIDATION_DIR
        / "03_database_capability_tests.csv",
        index=False
    )


    # ========================================================
    # 12. GENERATE VALIDATION SUMMARY
    # ========================================================

    summary = f"""
SQLITE ENTERPRISE DATABASE ARCHITECTURE
=======================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence
Stage: 4.1
Report date: {datetime.now().strftime('%Y-%m-%d')}

DATABASE ENVIRONMENT
--------------------
Database engine: SQLite
Database name: {DATABASE_PATH.name}
SQLite version: {sqlite_version}
Encoding: {encoding}

Database integrity passed:
{database_integrity_passed}

Foreign-key enforcement enabled:
{foreign_keys_enabled}

DATABASE ARCHITECTURE
---------------------
Required audit tables: 3
Audit tables verified: {audit_tables_verified}
Project metadata verified: {metadata_verified}

SOURCE DATA AVAILABILITY
------------------------
Expected enterprise datasets: 82
Available processed datasets: {len(processed_files)}
Processed file fingerprints verified: {verified_files}

DATABASE VALIDATION RESULTS
---------------------------
Tests assessed: {len(test_df)}
Tests passed: {tests_passed}
Tests failed: {tests_failed}

Database architecture ready:
{architecture_ready}

DETAILED VALIDATION RESULTS
---------------------------
{test_df.to_string(index=False)}

IMPLEMENTATION NOTES
--------------------
1. SQLite database created through DB Browser.
2. Python sqlite3 used for automated validation.
3. Temporary capability tests were rolled back.
4. Exact decimal text preservation was tested.
5. Actual financial arithmetic requires further validation.
6. Foreign-key enforcement is connection-specific.
7. Enterprise business tables have not yet been loaded.
8. Processed source datasets were not modified.
"""

    summary += (
        "\nStage 4.1 completed successfully.\n"
        if architecture_ready
        else "\nStage 4.1 requires further review.\n"
    )

    summary_path = (
        VALIDATION_DIR
        / "04_database_architecture_summary.txt"
    )

    summary_path.write_text(
        summary,
        encoding="utf-8"
    )

    print(summary)

    print("Validation reports:", VALIDATION_DIR)

finally:

    connection.close()
