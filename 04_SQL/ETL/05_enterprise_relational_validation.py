# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.4: Enterprise Relational Validation
# PURPOSE: Validate primary keys, foreign keys and cardinality
# ============================================================

from pathlib import Path
from datetime import datetime
import sqlite3
import pandas as pd

# ============================================================
# 1. PROJECT PATHS
# ============================================================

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
            / "73_sql_relationship_register.csv"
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
REFERENCE = ROOT / "02_Data" / "Reference"
OUTPUT = ROOT / "04_SQL" / "Validation"

OUTPUT.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("ENTERPRISE RELATIONAL VALIDATION")
print("=" * 70)
print(f"Project root: {ROOT}")
print(f"Database: {DATABASE}")

# ============================================================
# 2. LOAD VALIDATED METADATA
# ============================================================

manifest = pd.read_csv(
    QUALITY / "64_processed_dataset_manifest.csv"
)

relationships = pd.read_csv(
    QUALITY / "73_sql_relationship_register.csv"
)

schema_mapping = pd.read_csv(
    OUTPUT / "06_sqlite_column_type_mapping.csv"
)

generated_fk = pd.read_csv(
    OUTPUT / "07_generated_foreign_key_register.csv"
)

IDENTITY = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def as_boolean(series):
    values = (
        series.astype(str)
        .str.strip()
        .str.lower()
    )

    require(
        values.isin(["true", "false", "1", "0"]).all(),
        "Unexpected Boolean metadata values."
    )

    return values.isin(["true", "1"])

def quote(value):
    return '"' + str(value).replace('"', '""') + '"'

require(len(manifest) == 82, "Expected 82 tables.")

require(
    manifest["Table_Name"].is_unique,
    "Duplicate manifest table names."
)

require(
    manifest["Record_Count"].sum() == 2270230,
    "Unexpected manifest record count."
)

require(
    len(relationships) == 201,
    "Expected 201 relationship candidates."
)

require(
    not relationships.duplicated(IDENTITY).any(),
    "Duplicate relationship identities."
)

require(
    len(schema_mapping) == 922,
    "Expected 922 column mappings."
)

require(
    not schema_mapping.duplicated(
        ["Table_Name", "Column_Name"]
    ).any(),
    "Duplicate column mappings."
)

eligible = as_boolean(
    relationships["Eligible_For_Proposed_SQL_Model"]
)

technical = as_boolean(
    relationships["Technical_Candidate"]
)

approved = relationships[eligible].copy()

recovered = relationships[
    technical & ~eligible
].copy()

unresolved = relationships[
    ~technical & ~eligible
].copy()

require(len(approved) == 98, "Expected 98 approved relationships.")
require(len(recovered) == 12, "Expected 12 recovered relationships.")
require(len(unresolved) == 91, "Expected 91 unresolved relationships.")

expected_fk = set(
    approved[IDENTITY].itertuples(
        index=False, name=None
    )
)

generated_fk_set = set(
    generated_fk[IDENTITY].itertuples(
        index=False, name=None
    )
)

require(
    len(generated_fk) == 98
    and expected_fk == generated_fk_set,
    "Generated foreign keys differ from approved metadata."
)

department_map = manifest.set_index(
    "Table_Name"
)["Business_Process"].to_dict()

primary_key_map = manifest.set_index(
    "Table_Name"
)["Primary_Key"].to_dict()

# ============================================================
# 3. CONNECT TO SQLITE IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

primary_results = []
foreign_results = []
cardinality_results = []
recovered_results = []
exceptions = []

actual_fk = set()
actual_fk_count = 0

def add_exception(
    category,
    table,
    column,
    details,
    priority="High"
):
    exceptions.append({
        "Category": category,
        "Table_Name": table,
        "Column_Name": column,
        "Details": details,
        "Priority": priority
    })

try:

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("BEGIN")

    fk_enabled = (
        connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] == 1
    )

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

    table_inventory_valid = (
        actual_tables == expected_tables | audit_tables
    )

    require(
        expected_tables.issubset(actual_tables),
        "One or more expected business tables are missing."
    )

    schema_cache = {}

    # ========================================================
    # 4. PRIMARY-KEY AND SCHEMA VALIDATION
    # ========================================================

    print("\nVALIDATING PRIMARY KEYS")
    print("-" * 70)

    for position, row in enumerate(
        manifest.itertuples(index=False),
        start=1
    ):

        table = row.Table_Name
        key = row.Primary_Key

        qt = quote(table)
        qk = quote(key)

        schema = connection.execute(
            f"PRAGMA main.table_info({qt})"
        ).fetchall()

        schema_cache[table] = {
            column[1]: column
            for column in schema
        }

        declared_keys = [
            column[1]
            for column in sorted(
                schema, key=lambda x: x[5]
            )
            if column[5] > 0
        ]

        expected_schema = schema_mapping[
            schema_mapping["Table_Name"] == table
        ].sort_values("Column_Position")

        expected_columns = list(
            expected_schema["Column_Name"]
        )

        actual_columns = [
            column[1] for column in schema
        ]

        column_identity_valid = (
            actual_columns == expected_columns
        )

        expected_types = dict(zip(
            expected_schema["Column_Name"],
            expected_schema["SQLite_Type"]
        ))

        column_types_valid = (
            column_identity_valid
            and all(
                str(column[2]).upper()
                == str(
                    expected_types[column[1]]
                ).upper()
                for column in schema
            )
        )

        require(
            key in schema_cache[table],
            f"Expected primary key missing: {table}.{key}"
        )

        stats = connection.execute(f"""
            SELECT
                COUNT(*),
                COUNT(DISTINCT {qk}),
                COALESCE(SUM(
                    CASE WHEN {qk} IS NULL
                    THEN 1 ELSE 0 END
                ), 0),
                COALESCE(SUM(
                    CASE
                        WHEN {qk} IS NOT NULL
                         AND TRIM(
                            CAST({qk} AS TEXT),
                            CHAR(9) || CHAR(10) ||
                            CHAR(11) || CHAR(12) ||
                            CHAR(13) || ' '
                         ) = ''
                        THEN 1 ELSE 0
                    END
                ), 0)
            FROM {qt}
        """).fetchone()

        records, distinct, nulls, blanks = stats

        duplicate_keys = (
            records - nulls - distinct
        )

        pk_declared = declared_keys == [key]

        not_null_declared = (
            schema_cache[table][key][3] == 1
        )

        key_type_valid = (
            schema_cache[table][key][2].upper()
            == "TEXT"
        )

        pk_valid = all([
            pk_declared,
            not_null_declared,
            key_type_valid,
            records == int(row.Record_Count),
            records > 0,
            nulls == 0,
            blanks == 0,
            duplicate_keys == 0
        ])

        table_passed = all([
            pk_valid,
            column_identity_valid,
            column_types_valid
        ])

        primary_results.append({
            "Table_Name": table,
            "Business_Process": row.Business_Process,
            "Expected_Primary_Key": key,
            "Declared_Primary_Key": "|".join(declared_keys),
            "Record_Count": records,
            "Distinct_Primary_Keys": distinct,
            "NULL_Primary_Keys": nulls,
            "Blank_Primary_Keys": blanks,
            "Duplicate_Key_Excess_Rows": duplicate_keys,
            "Primary_Key_Declared": pk_declared,
            "NOT_NULL_Declared": not_null_declared,
            "Key_Type_Valid": key_type_valid,
            "Column_Identity_Valid": column_identity_valid,
            "Column_Types_Valid": column_types_valid,
            "Primary_Key_Valid": pk_valid,
            "Validation_Passed": table_passed
        })

        if not table_passed:
            add_exception(
                "Primary key or schema",
                table,
                key,
                "Primary-key or column-schema validation failed.",
                "Critical"
            )

        # Extract actual foreign-key definitions

        fk_rows = connection.execute(
            f"PRAGMA main.foreign_key_list({qt})"
        ).fetchall()

        actual_fk_count += len(fk_rows)

        for fk in fk_rows:

            (
                fk_id,
                sequence,
                parent_table,
                child_column,
                parent_column,
                on_update,
                on_delete,
                match_type
            ) = fk

            identity = (
                parent_table,
                parent_column,
                table,
                child_column
            )

            actual_fk.add(identity)

            if (
                sequence != 0
                or on_update.upper() != "NO ACTION"
                or on_delete.upper() != "NO ACTION"
            ):
                add_exception(
                    "Foreign-key definition",
                    table,
                    child_column,
                    "Unexpected composite key or referential action.",
                    "Critical"
                )

        print(
            f"[{position:02d}/82] "
            f"{table:<35} "
            f"{'PASSED' if table_passed else 'FAILED'}"
        )

    # ========================================================
    # 5. FOREIGN-KEY DEFINITION RECONCILIATION
    # ========================================================

    missing_fk = expected_fk - actual_fk
    unexpected_fk = actual_fk - expected_fk

    for parent, pk, child, fk in sorted(missing_fk):

        add_exception(
            "Missing foreign key",
            child,
            fk,
            f"Expected reference to {parent}.{pk}",
            "Critical"
        )

    for parent, pk, child, fk in sorted(
        unexpected_fk,
        key=str
    ):

        add_exception(
            "Unexpected foreign key",
            child,
            fk,
            f"Unexpected reference to {parent}.{pk}",
            "Critical"
        )

    # ========================================================
    # 6. RELATIONSHIP DATA VALIDATION FUNCTION
    # ========================================================

    def validate_relationship(row):

        parent = row.Parent_Table
        pk = row.Parent_Key
        child = row.Child_Table
        fk = row.Foreign_Key

        identity = (parent, pk, child, fk)

        require(
            parent in schema_cache
            and child in schema_cache,
            f"Relationship table missing: {identity}"
        )

        require(
            pk in schema_cache[parent]
            and fk in schema_cache[child],
            f"Relationship column missing: {identity}"
        )

        qp = quote(parent)
        qpk = quote(pk)
        qc = quote(child)
        qfk = quote(fk)

        parent_type = (
            schema_cache[parent][pk][2].upper()
        )

        child_type = (
            schema_cache[child][fk][2].upper()
        )

        types_compatible = (
            parent_type == child_type == "TEXT"
        )

        child_rows, populated, distinct = (
            connection.execute(f"""
                SELECT
                    COUNT(*),
                    COUNT({qfk}),
                    COUNT(DISTINCT {qfk} COLLATE BINARY)
                FROM {qc}
            """).fetchone()
        )

        orphan_rows = connection.execute(f"""
            SELECT COUNT(*)
            FROM {qc} AS c
            WHERE c.{qfk} IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM {qp} AS p
                  WHERE p.{qpk} COLLATE BINARY
                        = c.{qfk} COLLATE BINARY
              )
        """).fetchone()[0]

        matched = populated - orphan_rows

        match_rate = (
            100 * matched / populated
            if populated else None
        )

        parent_key_valid = (
            primary_key_map.get(parent) == pk
            and pk_validation_map.get(parent, False)
        )

        if populated == 0:
            cardinality = "Not assessable"

        elif not parent_key_valid:
            cardinality = "Parent key invalid"

        elif distinct == populated:
            cardinality = "One-to-one observed"

        else:
            cardinality = "One-to-many observed"

        technical_passed = all([
            parent_key_valid,
            types_compatible,
            populated > 0,
            orphan_rows == 0
        ])

        return {
            "Parent_Table": parent,
            "Parent_Key": pk,
            "Child_Table": child,
            "Foreign_Key": fk,
            "Parent_Department": department_map[parent],
            "Child_Department": department_map[child],
            "Cross_Department": (
                department_map[parent]
                != department_map[child]
            ),
            "Parent_Key_Valid": parent_key_valid,
            "Parent_SQL_Type": parent_type,
            "Child_SQL_Type": child_type,
            "Key_Types_Compatible": types_compatible,
            "Child_Record_Count": child_rows,
            "Child_NULL_Keys": child_rows - populated,
            "Child_Populated_Keys": populated,
            "Child_Distinct_Keys": distinct,
            "Matched_Rows": matched,
            "Orphan_Rows": orphan_rows,
            "Match_Rate_Percentage": match_rate,
            "Observed_Cardinality": cardinality,
            "Foreign_Key_Declared": identity in actual_fk,
            "Technical_Validation_Passed": technical_passed
        }

    pk_validation_map = {
        row["Table_Name"]: row["Primary_Key_Valid"]
        for row in primary_results
    }

    # ========================================================
    # 7. VALIDATE 98 IMPLEMENTED RELATIONSHIPS
    # ========================================================

    print("\nVALIDATING IMPLEMENTED FOREIGN KEYS")
    print("-" * 70)

    for position, row in enumerate(
        approved.itertuples(index=False),
        start=1
    ):

        result = validate_relationship(row)

        passed = (
            result["Technical_Validation_Passed"]
            and result["Foreign_Key_Declared"]
        )

        result["Validation_Passed"] = passed

        result["Relationship_Status"] = (
            "Implemented and validated"
            if passed
            else "Validation failed"
        )

        foreign_results.append(result)

        cardinality_results.append({
            **result,
            "Business_Cardinality_Confirmed": False,
            "Unique_Child_Constraint_Authorised": False
        })

        if not passed:

            add_exception(
                "Implemented relationship",
                row.Child_Table,
                row.Foreign_Key,
                "Implemented relationship failed validation.",
                "Critical"
            )

        print(
            f"[{position:02d}/98] "
            f"{row.Parent_Table} -> {row.Child_Table}: "
            f"{'PASSED' if passed else 'FAILED'}"
        )

    # ========================================================
    # 8. REVIEW 12 RECOVERED RELATIONSHIPS
    # ========================================================

    print("\nVALIDATING RECOVERED RELATIONSHIPS")
    print("-" * 70)

    for position, row in enumerate(
        recovered.itertuples(index=False),
        start=1
    ):

        result = validate_relationship(row)

        passed = (
            result["Technical_Validation_Passed"]
            and not result["Foreign_Key_Declared"]
        )

        result["Validation_Passed"] = passed

        result["Final_Business_Review_Required"] = True
        result["Approved_For_Constraint"] = False

        result["Relationship_Status"] = (
            "Technically valid - business review required"
            if passed
            else "Technical review required"
        )

        recovered_results.append(result)

        cardinality_results.append({
            **result,
            "Business_Cardinality_Confirmed": False,
            "Unique_Child_Constraint_Authorised": False
        })

        if not passed:

            add_exception(
                "Recovered relationship",
                row.Child_Table,
                row.Foreign_Key,
                "Recovered relationship requires technical review."
            )

        print(
            f"[{position:02d}/12] "
            f"{row.Parent_Table} -> {row.Child_Table}: "
            f"{'PASSED' if passed else 'REVIEW'}"
        )

    # ========================================================
    # 9. DOCUMENT UNRESOLVED RELATIONSHIPS
    # ========================================================

    unresolved = unresolved.copy()

    unresolved["Parent_Department"] = (
        unresolved["Parent_Table"].map(department_map)
    )

    unresolved["Child_Department"] = (
        unresolved["Child_Table"].map(department_map)
    )

    unresolved["Cross_Department"] = (
        unresolved["Parent_Department"]
        != unresolved["Child_Department"]
    )

    unresolved["Database_Constraint_Approved"] = False
    unresolved["Analytical_Join_Approved"] = False
    unresolved["Reassessed_In_Stage_4_4"] = False

    unresolved["Recommended_Action"] = (
        "Retain for business-definition and key review"
    )

    # ========================================================
    # 10. SQLITE ENGINE INTEGRITY
    # ========================================================

    engine_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    integrity_results = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    integrity_passed = (
        integrity_results == [("ok",)]
    )

    for violation in engine_violations:

        add_exception(
            "SQLite foreign-key violation",
            violation[0],
            "",
            str(violation),
            "Critical"
        )

    if not integrity_passed:

        add_exception(
            "Database integrity",
            "",
            "",
            str(integrity_results),
            "Critical"
        )

    if not table_inventory_valid:

        add_exception(
            "Table inventory",
            "",
            "",
            "Database table inventory differs from metadata.",
            "Critical"
        )

    if not fk_enabled:

        add_exception(
            "Foreign-key enforcement",
            "",
            "",
            "Foreign-key enforcement is not enabled.",
            "Critical"
        )

    if actual_fk_count != 98:

        add_exception(
            "Foreign-key count",
            "",
            "",
            f"Expected 98; found {actual_fk_count}.",
            "Critical"
        )

finally:

    connection.close()

# ============================================================
# 11. CONSOLIDATE RESULTS
# ============================================================

primary_df = pd.DataFrame(primary_results)
foreign_df = pd.DataFrame(foreign_results)
cardinality_df = pd.DataFrame(cardinality_results)
recovered_df = pd.DataFrame(recovered_results)

exception_df = pd.DataFrame(
    exceptions,
    columns=[
        "Category",
        "Table_Name",
        "Column_Name",
        "Details",
        "Priority"
    ]
)

valid_pk = int(
    primary_df["Primary_Key_Valid"].sum()
)

valid_schema = int(
    primary_df["Validation_Passed"].sum()
)

valid_fk = int(
    foreign_df["Validation_Passed"].sum()
)

valid_recovered = int(
    recovered_df["Validation_Passed"].sum()
)

one_to_one = int(
    (
        cardinality_df["Observed_Cardinality"]
        == "One-to-one observed"
    ).sum()
)

one_to_many = int(
    (
        cardinality_df["Observed_Cardinality"]
        == "One-to-many observed"
    ).sum()
)

cross_department = int(
    foreign_df["Cross_Department"].sum()
)

orphan_rows = int(
    foreign_df["Orphan_Rows"].sum()
)

critical_exceptions = int(
    (exception_df["Priority"] == "Critical").sum()
)

overall_passed = all([
    table_inventory_valid,
    valid_pk == 82,
    valid_schema == 82,
    valid_fk == 98,
    valid_recovered == 12,
    actual_fk_count == 98,
    not missing_fk,
    not unexpected_fk,
    orphan_rows == 0,
    fk_enabled,
    integrity_passed,
    len(engine_violations) == 0,
    len(exception_df) == 0
])

# ============================================================
# 12. EXPORT VALIDATION REPORTS
# ============================================================

reports = {
    "22_primary_key_validation.csv": primary_df,
    "23_foreign_key_validation.csv": foreign_df,
    "24_relationship_cardinality.csv": cardinality_df,
    "25_recovered_relationship_review.csv": recovered_df,
    "26_unresolved_relationship_register.csv": unresolved,
    "27_relational_validation_exceptions.csv": exception_df
}

for filename, dataframe in reports.items():

    dataframe.to_csv(
        OUTPUT / filename,
        index=False
    )

# ============================================================
# 13. FINAL VALIDATION SUMMARY
# ============================================================

summary = f"""
============================================================
ENTERPRISE RELATIONAL VALIDATION SUMMARY
STAGE 4.4
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

DATABASE ENVIRONMENT
------------------------------------------------------------
Database: {DATABASE.name}
Total database tables: {len(actual_tables)}
Table inventory valid: {table_inventory_valid}
Foreign-key enforcement enabled: {fk_enabled}
Database integrity passed: {integrity_passed}

PRIMARY-KEY VALIDATION
------------------------------------------------------------
Business tables assessed: {len(primary_df)}
Valid primary keys: {valid_pk}
Invalid primary keys: {82 - valid_pk}
Tables passing schema validation: {valid_schema}
Expected column mappings: {len(schema_mapping)}

FOREIGN-KEY VALIDATION
------------------------------------------------------------
Expected implemented foreign keys: 98
Actual foreign-key definitions: {actual_fk_count}
Implemented relationships passed: {valid_fk}
Implemented relationships failed: {98 - valid_fk}
Missing foreign-key definitions: {len(missing_fk)}
Unexpected foreign-key definitions: {len(unexpected_fk)}
Orphan rows across implemented relationships: {orphan_rows}
SQLite foreign-key violations: {len(engine_violations)}

RECOVERED RELATIONSHIPS
------------------------------------------------------------
Recovered relationships assessed: {len(recovered_df)}
Recovered relationships technically passed: {valid_recovered}
Recovered relationships requiring technical review: {12 - valid_recovered}
Recovered relationships awaiting business approval: 12
Additional constraints implemented: 0

UNRESOLVED RELATIONSHIPS
------------------------------------------------------------
Unresolved relationships documented: {len(unresolved)}
Unresolved relationships automatically approved: 0
Unresolved relationships reassessed: 0

CARDINALITY ASSESSMENT
------------------------------------------------------------
Relationships assessed: {len(cardinality_df)}
Observed one-to-one relationships: {one_to_one}
Observed one-to-many relationships: {one_to_many}
Other cardinality classifications: {len(cardinality_df) - one_to_one - one_to_many}
Implemented cross-department relationships: {cross_department}

QUALITY CONTROL
------------------------------------------------------------
Total validation exceptions: {len(exception_df)}
Critical exceptions: {critical_exceptions}
Database modified: False
Business records inserted: 0
Business records deleted: 0

FINAL ASSESSMENT
------------------------------------------------------------
Overall relational validation passed: {overall_passed}
Business approval still required for recovered relationships: True

============================================================
"""

summary_path = (
    OUTPUT / "28_relational_validation_summary.txt"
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