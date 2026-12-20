# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.5: Database Integrity and Financial Precision
# PURPOSE: Source-to-database reconciliation and exact
#          numeric precision validation
# ============================================================

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, localcontext
from collections import Counter
import hashlib
import sqlite3
import csv
import re
import math
import pandas as pd

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

EXPECTED_TABLES = 82
EXPECTED_RECORDS = 2270230
EXPECTED_COLUMNS = 922
EXPECTED_CELLS = 28842985
EXPECTED_MISSING = 1050272

candidates = [
    Path.cwd(),
    *Path(__file__).resolve().parents,
    Path(
        r"D:\Academic\Project"
        r"\Enterprise_Business_Health_Intelligence"
    )
]

ROOT = next(
    (
        p for p in candidates
        if (
            p / "02_Data"
            / "Data_Quality_Reports"
            / "64_processed_dataset_manifest.csv"
        ).is_file()
    ),
    None
)

if ROOT is None:
    raise FileNotFoundError(
        "Project root could not be located."
    )

DATABASE = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

QUALITY = ROOT / "02_Data" / "Data_Quality_Reports"

SOURCE = (
    ROOT / "02_Data" / "Processed"
    / "02_Analysis_Ready"
)

OUTPUT = ROOT / "04_SQL" / "Validation"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not DATABASE.is_file():
    raise FileNotFoundError(DATABASE)

print("=" * 72)
print("DATABASE INTEGRITY AND FINANCIAL PRECISION VALIDATION")
print("=" * 72)
print(f"Project root: {ROOT}")
print(f"Database: {DATABASE}")
print(f"Processed source: {SOURCE}")

# ============================================================
# 2. LOAD CERTIFIED METADATA
# ============================================================

manifest = pd.read_csv(
    QUALITY / "64_processed_dataset_manifest.csv"
)

mapping = pd.read_csv(
    OUTPUT / "06_sqlite_column_type_mapping.csv"
)

def require(condition, message):
    if not condition:
        raise ValueError(message)

require(
    len(manifest) == EXPECTED_TABLES,
    "Unexpected number of manifest tables."
)

require(
    manifest["Table_Name"].is_unique,
    "Duplicate manifest tables."
)

require(
    manifest["Record_Count"].sum() == EXPECTED_RECORDS,
    "Unexpected source record count."
)

require(
    manifest["Column_Count"].sum() == EXPECTED_COLUMNS,
    "Unexpected source column count."
)

require(
    manifest["Missing_Cells"].sum() == EXPECTED_MISSING,
    "Unexpected source missing-cell count."
)

require(
    len(mapping) == EXPECTED_COLUMNS,
    "Unexpected number of column mappings."
)

require(
    not mapping.duplicated(
        ["Table_Name", "Column_Name"]
    ).any(),
    "Duplicate column mappings."
)

require(
    set(mapping["Table_Name"])
    == set(manifest["Table_Name"]),
    "Column mapping and manifest tables differ."
)

# ============================================================
# 3. SUPPORT FUNCTIONS
# ============================================================

def quote(value):
    return '"' + str(value).replace('"', '""') + '"'


def fingerprint(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def is_missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def exact_decimal(value):

    number = Decimal(str(value).strip())

    if not number.is_finite():
        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return number


def expected_database_value(value, sqlite_type):

    if is_missing(value):
        return None

    if sqlite_type == "INTEGER":

        cleaned = value.strip()

        if not re.fullmatch(r"[+-]?\d+", cleaned):
            raise ValueError(
                f"Invalid integer: {value}"
            )

        number = int(cleaned)

        if not -(2 ** 63) <= number <= 2 ** 63 - 1:
            raise OverflowError(
                "Integer exceeds SQLite storage range."
            )

        return number

    return value


def valid_temporal(value, source_type):

    try:

        cleaned = str(value).strip()

        if source_type == "DATE":

            if not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}",
                cleaned
            ):
                return False

            date.fromisoformat(cleaned)

        else:

            datetime.fromisoformat(
                cleaned.replace("Z", "+00:00")
            )

        return True

    except (ValueError, TypeError):
        return False


def detect_encoding(path):

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            with path.open(
                "r",
                encoding=encoding,
                newline=""
            ) as file:

                for _ in file:
                    pass

            return encoding

        except UnicodeDecodeError:
            continue

    raise UnicodeError(
        f"Unable to decode source file: {path}"
    )


def decimal_shape(number):

    exponent = number.as_tuple().exponent

    scale = max(0, -exponent)

    integer_digits = (
        max(0, number.adjusted() + 1)
        if number != 0 else 0
    )

    return integer_digits, scale


def storage_type(value):

    if value is None:
        return "null"

    if isinstance(value, int):
        return "integer"

    if isinstance(value, float):
        return "real"

    if isinstance(value, str):
        return "text"

    if isinstance(value, bytes):
        return "blob"

    return "unknown"


# ============================================================
# 4. IDENTIFY PROCESSED SOURCE FILES
# ============================================================

source_files = {}

for path in SOURCE.rglob("*.csv"):

    require(
        path.stem not in source_files,
        f"Duplicate source file: {path.stem}"
    )

    source_files[path.stem] = path

require(
    set(source_files) == set(manifest["Table_Name"]),
    "Processed source inventory differs from manifest."
)

source_hashes = {}

print("\nVERIFYING SOURCE FILE FINGERPRINTS")
print("-" * 72)

for row in manifest.itertuples(index=False):

    path = source_files[row.Table_Name]

    current_hash = fingerprint(path)

    require(
        current_hash.lower()
        == str(row.Processed_SHA256).lower(),
        f"Source fingerprint mismatch: {row.Table_Name}"
    )

    source_hashes[row.Table_Name] = current_hash

print("All 82 processed source fingerprints verified.")

# ============================================================
# 5. INITIALISE VALIDATION REGISTERS
# ============================================================

table_results = []
column_results = []
numeric_results = []
aggregation_results = []
temporal_results = []
missing_results = []
exceptions = []

MAX_EXCEPTION_EXAMPLES = 1000

total_exception_events = 0


def add_exception(
    table,
    column,
    issue,
    key="",
    details=""
):

    global total_exception_events

    total_exception_events += 1

    if len(exceptions) < MAX_EXCEPTION_EXAMPLES:

        exceptions.append({
            "Table_Name": table,
            "Column_Name": column,
            "Primary_Key": key,
            "Issue_Type": issue,
            "Details": details
        })


# ============================================================
# 6. OPEN DATABASE IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

try:

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("BEGIN")

    actual_tables = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM main.sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
        """)
    }

    expected_tables = set(manifest["Table_Name"])

    audit_tables = {
        "audit_project_metadata",
        "audit_data_loading",
        "audit_database_validation"
    }

    require(
        actual_tables == expected_tables | audit_tables,
        "Database table inventory mismatch."
    )

    # ========================================================
    # 7. CELL-LEVEL SOURCE RECONCILIATION
    # ========================================================

    print("\nRECONCILING SOURCE AND DATABASE VALUES")
    print("-" * 72)

    for position, table_row in enumerate(
        manifest.itertuples(index=False),
        start=1
    ):

        table = table_row.Table_Name
        primary_key = table_row.Primary_Key
        path = source_files[table]

        qt = quote(table)
        qk = quote(primary_key)

        table_mapping = mapping[
            mapping["Table_Name"] == table
        ].sort_values("Column_Position")

        columns = list(
            table_mapping["Column_Name"]
        )

        source_types = list(
            table_mapping["Validated_Source_Type"]
            .astype(str)
            .str.upper()
        )

        sqlite_types = list(
            table_mapping["SQLite_Type"]
            .astype(str)
            .str.upper()
        )

        schema = connection.execute(
            f"PRAGMA main.table_info({qt})"
        ).fetchall()

        require(
            [col[1] for col in schema] == columns,
            f"Column identity mismatch: {table}"
        )

        require(
            [col[2].upper() for col in schema]
            == sqlite_types,
            f"Declared SQLite type mismatch: {table}"
        )

        require(
            primary_key in columns,
            f"Missing primary key: {table}"
        )

        pk_index = columns.index(primary_key)

        width = len(columns)

        numeric_indices = [
            i for i, kind in enumerate(source_types)
            if kind.startswith("DECIMAL")
            or kind == "BIGINT"
        ]

        decimal_indices = [
            i for i in numeric_indices
            if source_types[i].startswith("DECIMAL")
        ]

        temporal_indices = [
            i for i, kind in enumerate(source_types)
            if kind in ["DATE", "TIMESTAMP"]
        ]

        # Column-level counters

        source_missing = [0] * width
        database_missing = [0] * width
        missing_mismatches = [0] * width
        value_mismatches = [0] * width
        storage_mismatches = [0] * width

        storage_counts = [
            Counter() for _ in columns
        ]

        numeric_mismatches = {
            i: 0 for i in numeric_indices
        }

        numeric_populated = {
            i: 0 for i in numeric_indices
        }

        temporal_populated = {
            i: 0 for i in temporal_indices
        }

        temporal_invalid = {
            i: 0 for i in temporal_indices
        }

        source_sums = {
            i: Decimal("0")
            for i in numeric_indices
        }

        database_sums = {
            i: Decimal("0")
            for i in numeric_indices
        }

        max_integer_digits = {
            i: 0 for i in numeric_indices
        }

        max_decimal_scale = {
            i: 0 for i in numeric_indices
        }

        seen_keys = set()

        source_rows = 0
        matched_rows = 0
        missing_database_rows = 0
        duplicate_source_keys = 0

        selected_columns = ", ".join(
            quote(col) for col in columns
        )

        # Load this table into a primary-key lookup.
        # Only one business table is held at a time.

        database_lookup = {}

        for db_row in connection.execute(
            f"SELECT {selected_columns} FROM {qt}"
        ):

            key = db_row[pk_index]

            require(
                key not in database_lookup,
                f"Duplicate database key: {table}"
            )

            database_lookup[key] = db_row

        database_rows = len(database_lookup)

        encoding = detect_encoding(path)

        # Use high-precision decimal arithmetic.
        # Precision 100 exceeds the validated source
        # precision plus the digits required for row totals.

        with localcontext() as context:

            context.prec = 100

            with path.open(
                "r",
                encoding=encoding,
                newline=""
            ) as file:

                reader = csv.reader(
                    file,
                    strict=True
                )

                header = next(reader)

                require(
                    header == columns,
                    f"CSV header mismatch: {table}"
                )

                for raw_row in reader:

                    if not raw_row:
                        continue

                    require(
                        len(raw_row) == width,
                        f"Invalid CSV row width: {table}"
                    )

                    source_rows += 1

                    expected_row = [
                        expected_database_value(
                            raw_row[i],
                            sqlite_types[i]
                        )
                        for i in range(width)
                    ]

                    key = expected_row[pk_index]

                    if key is None:

                        add_exception(
                            table,
                            primary_key,
                            "Missing source primary key"
                        )

                    if key in seen_keys:

                        duplicate_source_keys += 1

                        add_exception(
                            table,
                            primary_key,
                            "Duplicate source primary key",
                            key
                        )

                    seen_keys.add(key)

                    # Source counts and exact numeric totals

                    for i in range(width):

                        if expected_row[i] is None:
                            source_missing[i] += 1

                    for i in numeric_indices:

                        value = expected_row[i]

                        if value is None:
                            continue

                        number = exact_decimal(value)

                        source_sums[i] += number
                        numeric_populated[i] += 1

                        digits, scale = decimal_shape(
                            number
                        )

                        max_integer_digits[i] = max(
                            max_integer_digits[i],
                            digits
                        )

                        max_decimal_scale[i] = max(
                            max_decimal_scale[i],
                            scale
                        )

                    # Locate corresponding database record

                    if key not in database_lookup:

                        missing_database_rows += 1

                        add_exception(
                            table,
                            primary_key,
                            "Source record absent from database",
                            key
                        )

                        continue

                    db_row = database_lookup.pop(key)

                    matched_rows += 1

                    for i, column in enumerate(columns):

                        expected = expected_row[i]
                        actual = db_row[i]

                        actual_storage = storage_type(actual)

                        storage_counts[i][
                            actual_storage
                        ] += 1

                        if actual is None:
                            database_missing[i] += 1

                        expected_storage = (
                            "null"
                            if expected is None
                            else sqlite_types[i].lower()
                        )

                        if actual_storage != expected_storage:

                            storage_mismatches[i] += 1

                            add_exception(
                                table,
                                column,
                                "SQLite storage type mismatch",
                                key,
                                (
                                    f"Expected {expected_storage}; "
                                    f"found {actual_storage}"
                                )
                            )

                        if (
                            (expected is None)
                            != (actual is None)
                        ):

                            missing_mismatches[i] += 1

                            add_exception(
                                table,
                                column,
                                "Missing-value position mismatch",
                                key
                            )

                        if (
                            expected != actual
                            or type(expected) is not type(actual)
                        ):

                            value_mismatches[i] += 1

                            add_exception(
                                table,
                                column,
                                "Source-to-database value mismatch",
                                key
                            )

                    # Numeric precision validation

                    for i in numeric_indices:

                        expected = expected_row[i]
                        actual = db_row[i]

                        try:

                            if actual is not None:

                                actual_number = exact_decimal(
                                    actual
                                )

                                database_sums[i] += actual_number

                            else:
                                actual_number = None

                            expected_number = (
                                exact_decimal(expected)
                                if expected is not None
                                else None
                            )

                            if expected_number != actual_number:

                                numeric_mismatches[i] += 1

                                add_exception(
                                    table,
                                    columns[i],
                                    "Numeric precision mismatch",
                                    key
                                )

                        except Exception as error:

                            numeric_mismatches[i] += 1

                            add_exception(
                                table,
                                columns[i],
                                "Invalid database numeric value",
                                key,
                                str(error)
                            )

                    # Temporal validation

                    for i in temporal_indices:

                        actual = db_row[i]

                        if actual is None:
                            continue

                        temporal_populated[i] += 1

                        if not valid_temporal(
                            actual,
                            source_types[i]
                        ):

                            temporal_invalid[i] += 1

                            add_exception(
                                table,
                                columns[i],
                                "Invalid temporal value",
                                key
                            )

            # Remaining lookup entries are unexpected rows

            unexpected_database_rows = len(
                database_lookup
            )

            for key, db_row in database_lookup.items():

                add_exception(
                    table,
                    primary_key,
                    "Unexpected database record",
                    key
                )

                for i, actual in enumerate(db_row):

                    storage_counts[i][
                        storage_type(actual)
                    ] += 1

                    if actual is None:
                        database_missing[i] += 1

                for i in numeric_indices:

                    if db_row[i] is not None:

                        try:

                            database_sums[i] += exact_decimal(
                                db_row[i]
                            )

                        except Exception:

                            numeric_mismatches[i] += 1

            # =================================================
            # 8. COLUMN-LEVEL VALIDATION
            # =================================================

            row_identity_valid = all([
                missing_database_rows == 0,
                unexpected_database_rows == 0,
                duplicate_source_keys == 0,
                source_rows == database_rows
            ])

            for i, column in enumerate(columns):

                counts = storage_counts[i]

                column_passed = all([
                    row_identity_valid,
                    value_mismatches[i] == 0,
                    storage_mismatches[i] == 0,
                    missing_mismatches[i] == 0
                ])

                column_results.append({
                    "Table_Name": table,
                    "Column_Name": column,
                    "Validated_Source_Type": source_types[i],
                    "Expected_SQLite_Type": sqlite_types[i],
                    "Source_Rows": source_rows,
                    "Database_Rows": database_rows,
                    "TEXT_Values": counts["text"],
                    "INTEGER_Values": counts["integer"],
                    "REAL_Values": counts["real"],
                    "BLOB_Values": counts["blob"],
                    "NULL_Values": counts["null"],
                    "Storage_Type_Mismatches": (
                        storage_mismatches[i]
                    ),
                    "Value_Mismatches": value_mismatches[i],
                    "Validation_Passed": column_passed
                })

                missing_results.append({
                    "Table_Name": table,
                    "Column_Name": column,
                    "Source_Missing_Cells": source_missing[i],
                    "Database_NULL_Cells": database_missing[i],
                    "Missing_Count_Difference": (
                        database_missing[i]
                        - source_missing[i]
                    ),
                    "Missing_Position_Mismatches": (
                        missing_mismatches[i]
                    ),
                    "Missing_Values_Preserved": (
                        row_identity_valid
                        and source_missing[i]
                        == database_missing[i]
                        and missing_mismatches[i] == 0
                    )
                })

            # =================================================
            # 9. EXACT NUMERIC PRECISION
            # =================================================

            for i in numeric_indices:

                precision_passed = all([
                    row_identity_valid,
                    numeric_mismatches[i] == 0,
                    value_mismatches[i] == 0,
                    storage_mismatches[i] == 0
                ])

                numeric_results.append({
                    "Table_Name": table,
                    "Column_Name": columns[i],
                    "Validated_Source_Type": source_types[i],
                    "SQLite_Type": sqlite_types[i],
                    "Populated_Source_Values": (
                        numeric_populated[i]
                    ),
                    "Maximum_Integer_Digits": (
                        max_integer_digits[i]
                    ),
                    "Maximum_Decimal_Scale": (
                        max_decimal_scale[i]
                    ),
                    "Numeric_Mismatches": (
                        numeric_mismatches[i]
                    ),
                    "Precision_Loss_Detected": (
                        numeric_mismatches[i] > 0
                    ),
                    "Precision_Validation_Passed": (
                        precision_passed
                    )
                })

            # =================================================
            # 10. DECIMAL AGGREGATION VALIDATION
            # =================================================

            for i in decimal_indices:

                column = columns[i]
                qc = quote(column)

                source_total = source_sums[i]
                database_total = database_sums[i]

                exact_difference = (
                    database_total - source_total
                )

                sqlite_total = connection.execute(
                    f"""
                    SELECT SUM(CAST({qc} AS REAL))
                    FROM {qt}
                    """
                ).fetchone()[0]

                if sqlite_total is None:

                    sqlite_difference = None

                elif not math.isfinite(sqlite_total):

                    sqlite_difference = None

                else:

                    sqlite_difference = (
                        Decimal.from_float(sqlite_total)
                        - database_total
                    )

                aggregation_results.append({
                    "Table_Name": table,
                    "Column_Name": column,
                    "Business_Process": (
                        table_row.Business_Process
                    ),
                    "Validated_Source_Type": source_types[i],
                    "Populated_Source_Values": (
                        numeric_populated[i]
                    ),
                    "Source_Exact_Total": str(source_total),
                    "Database_Exact_Total": str(database_total),
                    "Exact_Aggregation_Difference": (
                        str(exact_difference)
                    ),
                    "SQLite_REAL_Total": sqlite_total,
                    "SQLite_REAL_Difference": (
                        str(sqlite_difference)
                        if sqlite_difference is not None
                        else None
                    ),
                    "Exact_Aggregation_Passed": (
                        row_identity_valid
                        and exact_difference == 0
                        and numeric_mismatches[i] == 0
                    ),
                    "Recommended_Aggregation": (
                        "Python Decimal or validated scaled integer"
                    ),
                    "Business_Metric_Validated": False
                })

        # =====================================================
        # 11. TEMPORAL INTEGRITY
        # =====================================================

        for i in temporal_indices:

            temporal_results.append({
                "Table_Name": table,
                "Column_Name": columns[i],
                "Temporal_Type": source_types[i],
                "Populated_Database_Values": (
                    temporal_populated[i]
                ),
                "Invalid_Temporal_Values": (
                    temporal_invalid[i]
                ),
                "Source_Value_Mismatches": (
                    value_mismatches[i]
                ),
                "Temporal_Validation_Passed": (
                    row_identity_valid
                    and temporal_invalid[i] == 0
                    and value_mismatches[i] == 0
                )
            })

        # =====================================================
        # 12. TABLE-LEVEL RECONCILIATION
        # =====================================================

        table_passed = all([
            row_identity_valid,
            source_rows == int(table_row.Record_Count),
            database_rows == int(table_row.Record_Count),
            width == int(table_row.Column_Count),
            sum(source_missing)
            == int(table_row.Missing_Cells),
            sum(database_missing)
            == int(table_row.Missing_Cells),
            sum(value_mismatches) == 0,
            sum(storage_mismatches) == 0,
            sum(missing_mismatches) == 0,
            sum(numeric_mismatches.values()) == 0,
            sum(temporal_invalid.values()) == 0
        ])

        table_results.append({
            "Table_Name": table,
            "Business_Process": table_row.Business_Process,
            "Source_Records": source_rows,
            "Database_Records": database_rows,
            "Matched_Records": matched_rows,
            "Missing_Database_Records": (
                missing_database_rows
            ),
            "Unexpected_Database_Records": (
                unexpected_database_rows
            ),
            "Duplicate_Source_Keys": duplicate_source_keys,
            "Column_Count": width,
            "Source_Cells_Assessed": source_rows * width,
            "Matched_Cells_Compared": matched_rows * width,
            "Source_Missing_Cells": sum(source_missing),
            "Database_NULL_Cells": sum(database_missing),
            "Value_Mismatches": sum(value_mismatches),
            "Storage_Type_Mismatches": (
                sum(storage_mismatches)
            ),
            "Missing_Position_Mismatches": (
                sum(missing_mismatches)
            ),
            "Numeric_Mismatches": (
                sum(numeric_mismatches.values())
            ),
            "Invalid_Temporal_Values": (
                sum(temporal_invalid.values())
            ),
            "Table_Reconciliation_Passed": table_passed
        })

        print(
            f"[{position:02d}/82] "
            f"{table:<35} "
            f"{source_rows:>9,} rows | "
            f"{'PASSED' if table_passed else 'FAILED'}"
        )

        del database_lookup
        del seen_keys

    # ========================================================
    # 13. DATABASE ENGINE INTEGRITY
    # ========================================================

    integrity_results = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    integrity_passed = (
        integrity_results == [("ok",)]
    )

    foreign_key_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if not integrity_passed:

        add_exception(
            "",
            "",
            "SQLite integrity check failed",
            details=str(integrity_results)
        )

    for violation in foreign_key_violations:

        add_exception(
            violation[0],
            "",
            "Foreign-key violation",
            details=str(violation)
        )

finally:

    connection.close()

# ============================================================
# 14. REVERIFY SOURCE FILE INTEGRITY
# ============================================================

source_integrity_passed = True

for table, path in source_files.items():

    if fingerprint(path) != source_hashes[table]:

        source_integrity_passed = False

        add_exception(
            table,
            "",
            "Source file changed during validation"
        )

# ============================================================
# 15. CONSOLIDATE VALIDATION RESULTS
# ============================================================

table_df = pd.DataFrame(table_results)
column_df = pd.DataFrame(column_results)
numeric_df = pd.DataFrame(numeric_results)
aggregation_df = pd.DataFrame(aggregation_results)
temporal_df = pd.DataFrame(temporal_results)
missing_df = pd.DataFrame(missing_results)

exception_df = pd.DataFrame(
    exceptions,
    columns=[
        "Table_Name",
        "Column_Name",
        "Primary_Key",
        "Issue_Type",
        "Details"
    ]
)

total_source_records = int(
    table_df["Source_Records"].sum()
)

total_database_records = int(
    table_df["Database_Records"].sum()
)

total_cells = int(
    table_df["Source_Cells_Assessed"].sum()
)

matched_cells = int(
    table_df["Matched_Cells_Compared"].sum()
)

total_value_mismatches = int(
    table_df["Value_Mismatches"].sum()
)

total_storage_mismatches = int(
    table_df["Storage_Type_Mismatches"].sum()
)

total_missing_mismatches = int(
    table_df["Missing_Position_Mismatches"].sum()
)

total_source_missing = int(
    missing_df["Source_Missing_Cells"].sum()
)

total_database_missing = int(
    missing_df["Database_NULL_Cells"].sum()
)

tables_passed = int(
    table_df["Table_Reconciliation_Passed"].sum()
)

columns_passed = int(
    column_df["Validation_Passed"].sum()
)

numeric_passed = int(
    numeric_df["Precision_Validation_Passed"].sum()
)

aggregation_passed = int(
    aggregation_df["Exact_Aggregation_Passed"].sum()
)

temporal_passed = int(
    temporal_df["Temporal_Validation_Passed"].sum()
)

missing_passed = int(
    missing_df["Missing_Values_Preserved"].sum()
)

decimal_columns = int(
    numeric_df["Validated_Source_Type"]
    .str.startswith("DECIMAL").sum()
)

integer_columns = int(
    (
        numeric_df["Validated_Source_Type"]
        == "BIGINT"
    ).sum()
)

date_columns = int(
    (
        temporal_df["Temporal_Type"]
        == "DATE"
    ).sum()
)

timestamp_columns = int(
    (
        temporal_df["Temporal_Type"]
        == "TIMESTAMP"
    ).sum()
)

# Count non-zero floating-point differences.
# These are diagnostic findings, not source-value failures.

floating_point_differences = sum(
    Decimal(str(value)) != 0
    for value in aggregation_df[
        "SQLite_REAL_Difference"
    ].dropna()
)

overall_passed = all([
    len(table_df) == EXPECTED_TABLES,
    tables_passed == EXPECTED_TABLES,
    len(column_df) == EXPECTED_COLUMNS,
    columns_passed == EXPECTED_COLUMNS,
    total_source_records == EXPECTED_RECORDS,
    total_database_records == EXPECTED_RECORDS,
    total_cells == EXPECTED_CELLS,
    matched_cells == EXPECTED_CELLS,
    total_value_mismatches == 0,
    total_storage_mismatches == 0,
    total_missing_mismatches == 0,
    total_source_missing == EXPECTED_MISSING,
    total_database_missing == EXPECTED_MISSING,
    len(numeric_df) == 203,
    numeric_passed == 203,
    decimal_columns == 169,
    integer_columns == 34,
    len(aggregation_df) == 169,
    aggregation_passed == 169,
    len(temporal_df) == 119,
    temporal_passed == 119,
    date_columns == 114,
    timestamp_columns == 5,
    missing_passed == EXPECTED_COLUMNS,
    integrity_passed,
    len(foreign_key_violations) == 0,
    source_integrity_passed,
    total_exception_events == 0
])

# ============================================================
# 16. EXPORT VALIDATION REPORTS
# ============================================================

reports = {
    "30_source_database_reconciliation.csv": table_df,
    "31_column_storage_validation.csv": column_df,
    "32_numeric_precision_validation.csv": numeric_df,
    "33_financial_aggregation_validation.csv": aggregation_df,
    "34_temporal_integrity_validation.csv": temporal_df,
    "35_missing_value_reconciliation.csv": missing_df,
    "36_database_integrity_exceptions.csv": exception_df
}

for filename, dataframe in reports.items():

    dataframe.to_csv(
        OUTPUT / filename,
        index=False
    )

# ============================================================
# 17. GENERATE FINAL VALIDATION SUMMARY
# ============================================================

summary = f"""
============================================================
DATABASE INTEGRITY AND FINANCIAL PRECISION VALIDATION
STAGE 4.5
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

DATABASE ENVIRONMENT
------------------------------------------------------------
Database: {DATABASE.name}
Total database tables: {len(actual_tables)}
Processed source files verified: {len(source_hashes)}
Source integrity preserved: {source_integrity_passed}
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(foreign_key_violations)}

SOURCE-TO-DATABASE RECONCILIATION
------------------------------------------------------------
Business tables assessed: {len(table_df)}
Business tables passed: {tables_passed}
Business tables failed: {len(table_df) - tables_passed}

Source records: {total_source_records:,}
Database records: {total_database_records:,}
Record difference: {total_database_records - total_source_records:,}

Source cells assessed: {total_cells:,}
Matched cells compared: {matched_cells:,}
Source-to-database value mismatches: {total_value_mismatches:,}

COLUMN STORAGE VALIDATION
------------------------------------------------------------
Columns assessed: {len(column_df)}
Columns passed: {columns_passed}
Storage-type mismatches: {total_storage_mismatches:,}

NUMERIC PRECISION
------------------------------------------------------------
Numeric columns assessed: {len(numeric_df)}
Decimal columns: {decimal_columns}
Integer columns: {integer_columns}
Numeric columns passed: {numeric_passed}
Numeric columns failed: {len(numeric_df) - numeric_passed}

EXACT DECIMAL AGGREGATION
------------------------------------------------------------
Decimal aggregations assessed: {len(aggregation_df)}
Exact aggregations passed: {aggregation_passed}
Exact aggregations failed: {len(aggregation_df) - aggregation_passed}
SQLite REAL non-zero difference cases: {floating_point_differences}
Business financial metrics validated: 0

TEMPORAL INTEGRITY
------------------------------------------------------------
Temporal columns assessed: {len(temporal_df)}
Date columns: {date_columns}
Timestamp columns: {timestamp_columns}
Temporal columns passed: {temporal_passed}
Temporal columns failed: {len(temporal_df) - temporal_passed}

MISSING-VALUE RECONCILIATION
------------------------------------------------------------
Source missing cells: {total_source_missing:,}
Database NULL cells: {total_database_missing:,}
Missing-position mismatches: {total_missing_mismatches:,}
Columns preserving missing values: {missing_passed}

QUALITY CONTROL
------------------------------------------------------------
Total validation exception events: {total_exception_events}
Exception examples exported: {len(exception_df)}
Database modified: False
Business records inserted: 0
Business records deleted: 0
Processed source files modified: False

FINAL ASSESSMENT
------------------------------------------------------------
Overall database integrity and precision passed: {overall_passed}

============================================================
"""

summary_path = (
    OUTPUT / "37_database_integrity_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)
print("Validation reports saved successfully.")
print(f"Output directory: {OUTPUT}")

if not overall_passed:
    raise SystemExit(1)