
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.2: Automated Enterprise SQL Schema Generation
# DATABASE ENGINE: SQLite
# ============================================================

from pathlib import Path
from datetime import datetime
import sqlite3
import re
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
            / "64_processed_dataset_manifest.csv"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

REFERENCE_DIR = ROOT / "02_Data" / "Reference"

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

SQL_DIR = ROOT / "04_SQL"

SCHEMA_DIR = SQL_DIR / "Schema"

VALIDATION_DIR = SQL_DIR / "Validation"

DATABASE_PATH = (
    SQL_DIR
    / "Database"
    / "enterprise_business_health.db"
)

SCHEMA_DIR.mkdir(parents=True, exist_ok=True)

VALIDATION_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def read_csv(path):

    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False
    )


def is_true(value):

    return str(value).strip().lower() == "true"


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def sqlite_type(source_type):

    source_type = source_type.strip().upper()

    if source_type == "BIGINT":
        return "INTEGER"

    if source_type in {"TEXT", "DATE", "TIMESTAMP"}:
        return "TEXT"

    if re.fullmatch(
        r"(DECIMAL|NUMERIC)\s*\(\s*\d+\s*,\s*\d+\s*\)",
        source_type
    ):
        return "TEXT"

    raise ValueError(
        f"Unsupported source type: {source_type}"
    )


def storage_policy(source_type):

    source_type = source_type.upper()

    if source_type.startswith(("DECIMAL", "NUMERIC")):

        return "Preserve exact decimal text"

    if source_type == "BIGINT":

        return "Signed 64-bit integer"

    if source_type in {"DATE", "TIMESTAMP"}:

        return "Preserve validated temporal text"

    return "Preserve source text"


# ============================================================
# 3. LOAD VALIDATED ENTERPRISE METADATA
# ============================================================

tables = read_csv(
    REFERENCE_DIR
    / "33_enterprise_table_dictionary.csv"
)

types = read_csv(
    QUALITY_DIR
    / "58_final_data_type_mapping.csv"
)

manifest = read_csv(
    QUALITY_DIR
    / "64_processed_dataset_manifest.csv"
)

primary_keys = read_csv(
    QUALITY_DIR
    / "69_final_primary_key_validation.csv"
)

relationships = read_csv(
    QUALITY_DIR
    / "73_sql_relationship_register.csv"
)

architecture_tests = read_csv(
    VALIDATION_DIR
    / "03_database_capability_tests.csv"
)

if (
    len(architecture_tests) != 19
    or architecture_tests["Test_ID"].nunique() != 19
    or not architecture_tests["Passed"].map(is_true).all()
):

    raise ValueError(
        "Stage 4.1 validation requirements are not satisfied."
    )


# ============================================================
# 4. VALIDATE METADATA COVERAGE
# ============================================================

expected_tables = set(manifest["Table_Name"])

if len(manifest) != 82 or len(expected_tables) != 82:

    raise ValueError(
        "Expected 82 unique enterprise tables."
    )

for name, frame in [
    ("Table dictionary", tables),
    ("Primary-key register", primary_keys)
]:

    if (
        len(frame) != 82
        or set(frame["Table_Name"]) != expected_tables
    ):

        raise ValueError(
            f"{name} does not match the processed manifest."
        )

if len(types) != 922:

    raise ValueError(
        "Expected 922 validated column mappings."
    )

if types.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate column mappings detected."
    )

if set(types["Table_Name"]) != expected_tables:

    raise ValueError(
        "Column mappings do not cover all enterprise tables."
    )

if manifest["Record_Count"].astype(int).sum() != 2270230:

    raise ValueError(
        "Enterprise record totals do not reconcile."
    )

if manifest["Column_Count"].astype(int).sum() != 922:

    raise ValueError(
        "Enterprise column totals do not reconcile."
    )

if not primary_keys[
    "Exact_Primary_Key_Valid"
].map(is_true).all():

    raise ValueError(
        "Invalid primary-key candidates detected."
    )

if not primary_keys[
    "Normalised_Primary_Key_Valid"
].map(is_true).all():

    raise ValueError(
        "Normalised primary-key validation failed."
    )


# ============================================================
# 5. SELECT PROPOSED SQL RELATIONSHIPS
# ============================================================

relationship_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

if len(relationships) != 201:

    raise ValueError(
        "Expected 201 relationship candidates."
    )

if relationships.duplicated(
    relationship_columns
).any():

    raise ValueError(
        "Duplicate relationship candidates detected."
    )

eligible = relationships[
    relationships[
        "Eligible_For_Proposed_SQL_Model"
    ].map(is_true)
].copy()

excluded = relationships[
    ~relationships[
        "Eligible_For_Proposed_SQL_Model"
    ].map(is_true)
].copy()

if len(eligible) != 98:

    raise ValueError(
        "Expected 98 eligible proposed relationships."
    )

if not eligible[
    "Exact_Join_Compatible"
].map(is_true).all():

    raise ValueError(
        "Exact join validation failed."
    )

if not eligible[
    "Proposed_Key_Types_Compatible"
].map(is_true).all():

    raise ValueError(
        "Incompatible relationship key types."
    )

if eligible[
    "Final_Business_Review_Required"
].map(is_true).any():

    raise ValueError(
        "Unreviewed relationship selected for enforcement."
    )

pk_lookup = primary_keys.set_index(
    "Table_Name"
)["Primary_Key"].to_dict()

manifest_lookup = manifest.set_index("Table_Name")

table_lookup = tables.set_index("Table_Name")

type_lookup = types.set_index(
    ["Table_Name", "Column_Name"]
)["Recommended_SQL_Type"].to_dict()


# ============================================================
# 6. VALIDATE RELATIONSHIP STRUCTURE
# ============================================================

for row in eligible.itertuples(index=False):

    parent = row.Parent_Table
    child = row.Child_Table

    parent_key = row.Parent_Key
    child_key = row.Foreign_Key

    if parent not in expected_tables:

        raise ValueError(
            f"Unknown parent table: {parent}"
        )

    if child not in expected_tables:

        raise ValueError(
            f"Unknown child table: {child}"
        )

    if pk_lookup[parent] != parent_key:

        raise ValueError(
            f"Parent key is not the validated primary key: "
            f"{parent}.{parent_key}"
        )

    if (child, child_key) not in type_lookup:

        raise ValueError(
            f"Foreign-key column not found: "
            f"{child}.{child_key}"
        )

    parent_type = sqlite_type(
        type_lookup[(parent, parent_key)]
    )

    child_type = sqlite_type(
        type_lookup[(child, child_key)]
    )

    if parent_type != "TEXT" or child_type != "TEXT":

        raise ValueError(
            f"Unexpected identifier storage type: "
            f"{child}.{child_key}"
        )


# Detect potentially conflicting foreign-key definitions.

multiple_targets = (
    eligible.groupby(
        ["Child_Table", "Foreign_Key"]
    ).size()
)

if (multiple_targets > 1).any():

    raise ValueError(
        "A foreign-key column references multiple parent keys. "
        "Manual relationship review is required."
    )


# ============================================================
# 7. DETERMINE PARENT-FIRST TABLE ORDER
# ============================================================

dependencies = {
    table: set()
    for table in expected_tables
}

for row in eligible.itertuples(index=False):

    dependencies[row.Child_Table].add(
        row.Parent_Table
    )

creation_order = []

remaining = set(expected_tables)

while remaining:

    ready = sorted([
        table
        for table in remaining
        if dependencies[table].issubset(
            set(creation_order)
        )
    ])

    if not ready:

        raise ValueError(
            "Circular table dependency detected."
        )

    creation_order.extend(ready)

    remaining.difference_update(ready)


# ============================================================
# 8. GENERATE ENTERPRISE TABLE DEFINITIONS
# ============================================================

schema_statements = []

column_records = []

table_records = []

relationship_records = []

for position, table in enumerate(
    creation_order,
    start=1
):

    source_path = PROCESSED_DIR / f"{table}.csv"

    if not source_path.is_file():

        raise FileNotFoundError(source_path)

    try:

        source_header = pd.read_csv(
            source_path,
            nrows=0,
            encoding="utf-8-sig"
        ).columns.tolist()

    except UnicodeDecodeError:

        source_header = pd.read_csv(
            source_path,
            nrows=0,
            encoding="cp1252"
        ).columns.tolist()

    table_types = types[
        types["Table_Name"] == table
    ]

    expected_columns = set(
        table_types["Column_Name"]
    )

    if (
        set(source_header) != expected_columns
        or len(source_header) != len(table_types)
        or len(source_header)
            != int(manifest_lookup.loc[table, "Column_Count"])
    ):

        raise ValueError(
            f"Column mismatch in {table}"
        )

    if len({
        col.lower() for col in source_header
    }) != len(source_header):

        raise ValueError(
            f"SQLite column naming conflict in {table}"
        )

    primary_key = pk_lookup[table]

    if primary_key not in source_header:

        raise ValueError(
            f"Primary key missing in {table}"
        )

    definitions = []

    table_relationships = eligible[
        eligible["Child_Table"] == table
    ]

    foreign_key_columns = set(
        table_relationships["Foreign_Key"]
    )

    for column_position, column in enumerate(
        source_header,
        start=1
    ):

        original_type = type_lookup[
            (table, column)
        ]

        target_type = sqlite_type(original_type)

        definition = (
            f"    {quote_identifier(column)} "
            f"{target_type}"
        )

        is_primary = column == primary_key

        if is_primary:

            if target_type != "TEXT":

                raise ValueError(
                    f"Unexpected primary-key type: "
                    f"{table}.{column}"
                )

            definition += (
                " COLLATE BINARY NOT NULL PRIMARY KEY"
            )

        elif column in foreign_key_columns:

            definition += " COLLATE BINARY"

        definitions.append(definition)

        column_records.append({

            "Table_Name": table,

            "Column_Position": column_position,

            "Column_Name": column,

            "Validated_Source_Type": original_type,

            "SQLite_Type": target_type,

            "Primary_Key": is_primary,

            "Foreign_Key": column in foreign_key_columns,

            "Not_Null_Enforced": is_primary,

            "Storage_Policy": storage_policy(original_type)

        })

    for row in table_relationships.itertuples(index=False):

        constraint = (

            f"    FOREIGN KEY "
            f"({quote_identifier(row.Foreign_Key)})\n"

            f"        REFERENCES "
            f"{quote_identifier(row.Parent_Table)} "

            f"({quote_identifier(row.Parent_Key)})"

            f" ON UPDATE NO ACTION"

            f" ON DELETE NO ACTION"

        )

        definitions.append(constraint)

        relationship_records.append({

            "Parent_Table": row.Parent_Table,

            "Parent_Key": row.Parent_Key,

            "Child_Table": row.Child_Table,

            "Foreign_Key": row.Foreign_Key,

            "Schema_Status": "Included in generated DDL",

            "Database_Enforced": False

        })

    statement = (

        f"CREATE TABLE {quote_identifier(table)} (\n"

        + ",\n".join(definitions)

        + "\n);"

    )

    schema_statements.append(statement)

    table_records.append({

        "Creation_Order": position,

        "Table_Name": table,

        "Business_Process":
            table_lookup.loc[table, "Business_Process"],

        "Expected_Records":
            int(manifest_lookup.loc[table, "Record_Count"]),

        "Column_Count": len(source_header),

        "Primary_Key": primary_key,

        "Foreign_Key_Count": len(table_relationships),

        "Schema_Generated": True,

        "Production_Table_Created": False

    })


# ============================================================
# 9. TEST GENERATED SCHEMA IN MEMORY
# ============================================================

test_connection = sqlite3.connect(":memory:")

test_connection.execute(
    "PRAGMA foreign_keys = ON;"
)

try:

    for statement in schema_statements:

        test_connection.execute(statement)

    created_tables = {
        row[0]
        for row in test_connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%';
        """)
    }

    actual_columns = 0

    actual_primary_keys = 0

    actual_foreign_keys = 0

    actual_relationships = set()

    for table in creation_order:

        table_info = test_connection.execute(

            f"PRAGMA table_info("
            f"{quote_identifier(table)});"

        ).fetchall()

        foreign_keys = test_connection.execute(

            f"PRAGMA foreign_key_list("
            f"{quote_identifier(table)});"

        ).fetchall()

        actual_columns += len(table_info)

        expected_info = [
            record
            for record in column_records
            if record["Table_Name"] == table
        ]

        actual_definition = [
            (
                row[1],
                row[2],
                bool(row[3]),
                bool(row[5])
            )
            for row in table_info
        ]

        expected_definition = [
            (
                row["Column_Name"],
                row["SQLite_Type"],
                row["Not_Null_Enforced"],
                row["Primary_Key"]
            )
            for row in expected_info
        ]

        if actual_definition != expected_definition:

            raise ValueError(
                f"Generated column definition mismatch: {table}"
            )

        actual_primary_keys += sum(
            row[5] > 0
            for row in table_info
        )

        actual_foreign_keys += len(foreign_keys)

        for fk in foreign_keys:

            actual_relationships.add(
                (fk[2], fk[4], table, fk[3])
            )

    expected_relationships = set(
        eligible[
            relationship_columns
        ].itertuples(index=False, name=None)
    )

    relationship_definitions_match = (
        actual_relationships == expected_relationships
    )

    integrity_passed = (
        test_connection.execute(
            "PRAGMA integrity_check;"
        ).fetchall()
        == [("ok",)]
    )

    foreign_key_check_passed = (
        test_connection.execute(
            "PRAGMA foreign_key_check;"
        ).fetchall()
        == []
    )

finally:

    test_connection.close()


# ============================================================
# 10. VERIFY EXISTING PRODUCTION DATABASE
# ============================================================

if not DATABASE_PATH.is_file():

    raise FileNotFoundError(DATABASE_PATH)

production_connection = sqlite3.connect(
    DATABASE_PATH.as_uri() + "?mode=ro",
    uri=True
)

try:

    production_tables = {
        row[0]
        for row in production_connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%';
        """)
    }

finally:

    production_connection.close()

required_audit_tables = {

    "audit_project_metadata",

    "audit_data_loading",

    "audit_database_validation"

}

audit_tables_preserved = (
    required_audit_tables.issubset(
        production_tables
    )
)

existing_enterprise_tables = len(
    production_tables.intersection(
        expected_tables
    )
)


# ============================================================
# 11. CONSOLIDATE SCHEMA VALIDATION TESTS
# ============================================================

column_df = pd.DataFrame(column_records)

table_df = pd.DataFrame(table_records)

relationship_df = pd.DataFrame(
    relationship_records
)

type_distribution = (
    column_df["SQLite_Type"]
    .value_counts()
    .to_dict()
)

tests = [

    ("SC001", "Enterprise tables generated",
     len(schema_statements) == 82),

    ("SC002", "Column mappings generated",
     len(column_df) == 922),

    ("SC003", "Primary-key definitions generated",
     int(column_df["Primary_Key"].sum()) == 82),

    ("SC004", "Foreign-key definitions generated",
     len(relationship_df) == 98),

    ("SC005", "Unselected relationships excluded",
     len(excluded) == 103),

    ("SC006", "Parent-first creation order",
     len(creation_order) == 82),

    ("SC007", "SQLite test tables created",
     created_tables == expected_tables),

    ("SC008", "SQLite test columns verified",
     actual_columns == 922),

    ("SC009", "SQLite test primary keys verified",
     actual_primary_keys == 82),

    ("SC010", "SQLite test foreign keys verified",
     actual_foreign_keys == 98),

    ("SC011", "Exact relationship definitions verified",
     relationship_definitions_match),

    ("SC012", "Test database integrity",
     integrity_passed),

    ("SC013", "Empty-schema foreign-key check",
     foreign_key_check_passed),

    ("SC014", "Existing audit tables preserved",
     audit_tables_preserved),

    ("SC015", "Production enterprise tables not yet created",
     existing_enterprise_tables == 0),

    ("SC016", "SQLite storage type totals reconciled",
     type_distribution == {
         "TEXT": 888,
         "INTEGER": 34
     })

]

test_df = pd.DataFrame(

    tests,

    columns=[
        "Test_ID",
        "Validation_Test",
        "Passed"
    ]

)

test_df["Status"] = test_df["Passed"].map({

    True: "Passed",

    False: "Failed"

})

schema_ready = bool(
    test_df["Passed"].all()
)


# ============================================================
# 12. EXPORT SQL SCHEMA AND VALIDATION REPORTS
# ============================================================

if schema_ready:

    schema_path = (
        SCHEMA_DIR
        / "02_enterprise_table_schema.sql"
    )

    sql_content = (

        "-- Enterprise Business Health Intelligence\n"

        "-- Stage 4.2: Generated SQLite schema\n"

        "-- 82 enterprise tables and 98 proposed foreign keys\n"

        "-- Decimal values are preserved as exact text.\n\n"

        "PRAGMA foreign_keys = ON;\n\n"

        "BEGIN TRANSACTION;\n\n"

        + "\n\n".join(schema_statements)

        + "\n\nCOMMIT;\n"

    )

    schema_path.write_text(
        sql_content,
        encoding="utf-8"
    )

table_df.to_csv(

    VALIDATION_DIR
    / "05_enterprise_schema_inventory.csv",

    index=False

)

column_df.to_csv(

    VALIDATION_DIR
    / "06_sqlite_column_type_mapping.csv",

    index=False

)

relationship_df.to_csv(

    VALIDATION_DIR
    / "07_generated_foreign_key_register.csv",

    index=False

)

excluded.to_csv(

    VALIDATION_DIR
    / "08_excluded_relationship_register.csv",

    index=False

)

test_df.to_csv(

    VALIDATION_DIR
    / "09_schema_validation_tests.csv",

    index=False

)


# ============================================================
# 13. GENERATE SCHEMA VALIDATION SUMMARY
# ============================================================

summary = f"""
ENTERPRISE SQL SCHEMA GENERATION
================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence
Stage: 4.2
Report date: {datetime.now().strftime('%Y-%m-%d')}
Database engine: SQLite

ENTERPRISE SCHEMA
-----------------
Expected enterprise tables: 82
Generated enterprise tables: {len(schema_statements)}
Generated column definitions: {len(column_df)}
Generated primary keys: {int(column_df['Primary_Key'].sum())}
Generated foreign keys: {len(relationship_df)}
Excluded relationships: {len(excluded)}
Parent-first table order: {len(creation_order)}

SQLITE STORAGE TYPES
--------------------
{column_df['SQLite_Type'].value_counts().to_string()}

IN-MEMORY SCHEMA VALIDATION
---------------------------
Test tables created: {len(created_tables)}
Test columns verified: {actual_columns}
Test primary keys verified: {actual_primary_keys}
Test foreign keys verified: {actual_foreign_keys}
Relationship definitions match: {relationship_definitions_match}
Database integrity passed: {integrity_passed}
Empty-schema foreign-key check passed: {foreign_key_check_passed}

PRODUCTION DATABASE
-------------------
Existing audit tables preserved: {audit_tables_preserved}
Existing enterprise tables: {existing_enterprise_tables}
Production database modified: False
Enterprise records loaded: 0

VALIDATION RESULTS
------------------
Tests assessed: {len(test_df)}
Tests passed: {int(test_df['Passed'].sum())}
Tests failed: {int((~test_df['Passed']).sum())}

Schema ready for implementation:
{schema_ready}

DETAILED VALIDATION RESULTS
---------------------------
{test_df.to_string(index=False)}

IMPLEMENTATION NOTES
--------------------
1. SQL definitions were generated from validated metadata.
2. The schema was tested in an in-memory SQLite database.
3. Production database access was read-only.
4. Exact decimal values will initially be stored as TEXT.
5. Financial arithmetic requires separate validation.
6. Only 98 eligible proposed relationships were included.
7. The remaining 103 relationships were excluded.
8. No enterprise records have been loaded.
9. Foreign-key validation against actual loaded records
   remains a subsequent implementation requirement.
10. Non-primary-key nullability was not inferred as mandatory.
"""

summary += (

    "\nStage 4.2 completed successfully.\n"

    if schema_ready

    else "\nStage 4.2 requires further review.\n"

)

summary_path = (

    VALIDATION_DIR

    / "10_enterprise_schema_generation_summary.txt"

)

summary_path.write_text(

    summary,

    encoding="utf-8"

)

print(summary)

print("Schema directory:", SCHEMA_DIR)

print("Validation directory:", VALIDATION_DIR)

if not schema_ready:

    raise SystemExit(
        "Schema validation failed. Review the generated reports."
    )
