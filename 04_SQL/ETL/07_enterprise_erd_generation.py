# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.6: Enterprise Entity-Relationship Diagrams
# TECHNOLOGY: Python, SQLite and Mermaid
# PURPOSE: Automated enterprise architecture documentation
# ============================================================

from pathlib import Path
from datetime import datetime
from collections import Counter
from html import escape
import sqlite3
import re
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

EXPECTED_TABLES = 82
EXPECTED_COLUMNS = 922
EXPECTED_RECORDS = 2270230
EXPECTED_RELATIONSHIPS = 98
EXPECTED_CROSS_RELATIONSHIPS = 21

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
VALIDATION = ROOT / "04_SQL" / "Validation"
ERD_DIR = ROOT / "04_SQL" / "ER_Diagrams"

ERD_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION.mkdir(parents=True, exist_ok=True)

if not DATABASE.is_file():
    raise FileNotFoundError(DATABASE)

print("=" * 72)
print("ENTERPRISE ERD GENERATION")
print("Python + SQLite + Mermaid")
print("=" * 72)

print(f"Project root: {ROOT}")
print(f"Database: {DATABASE}")


# ============================================================
# 2. DEPARTMENTAL CONFIGURATION
# ============================================================

DEPARTMENTS = {
    "Finance, Accounting & Corporate Assets": {
        "short": "Finance & Accounting",
        "folder": "03_Finance_Accounting",
        "color": "#1E3A5F",
        "expected_tables": 12
    },

    "Sales, Customer & Service Management": {
        "short": "Sales & Customer",
        "folder": "04_Sales_Customer",
        "color": "#2563EB",
        "expected_tables": 25
    },

    "Procurement & Accounts Payable": {
        "short": "Procurement",
        "folder": "05_Procurement",
        "color": "#0F766E",
        "expected_tables": 9
    },

    "Manufacturing & Production": {
        "short": "Manufacturing",
        "folder": "06_Manufacturing",
        "color": "#B45309",
        "expected_tables": 15
    },

    "Inventory, Demand & Supply Planning": {
        "short": "Inventory & Planning",
        "folder": "07_Inventory_Planning",
        "color": "#7C3AED",
        "expected_tables": 7
    },

    "Human Resources, Time & Payroll": {
        "short": "Human Resources & Payroll",
        "folder": "08_Human_Resources",
        "color": "#BE185D",
        "expected_tables": 14
    }
}


# ============================================================
# 3. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):

    if not condition:
        raise ValueError(message)


def sql_quote(value):

    return '"' + str(value).replace('"', '""') + '"'


def safe_identifier(value):

    result = re.sub(
        r"[^A-Za-z0-9_]",
        "_",
        str(value)
    )

    if not result or result[0].isdigit():
        result = "E_" + result

    return result


def mermaid_type(value):

    return safe_identifier(
        str(value).upper()
    )


def html_text(value):

    return escape(str(value), quote=True)


# ============================================================
# 4. LOAD VALIDATED PROJECT METADATA
# ============================================================

manifest = pd.read_csv(
    QUALITY / "64_processed_dataset_manifest.csv"
)

approved_fk = pd.read_csv(
    VALIDATION / "07_generated_foreign_key_register.csv"
)

cardinality = pd.read_csv(
    VALIDATION / "24_relationship_cardinality.csv"
)

type_mapping = pd.read_csv(
    VALIDATION / "06_sqlite_column_type_mapping.csv"
)

IDENTITY = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

require(
    len(manifest) == EXPECTED_TABLES
    and manifest["Table_Name"].is_unique,
    "Invalid table manifest."
)

require(
    manifest["Record_Count"].sum()
    == EXPECTED_RECORDS,
    "Unexpected manifest record count."
)

require(
    manifest["Column_Count"].sum()
    == EXPECTED_COLUMNS,
    "Unexpected manifest column count."
)

require(
    len(approved_fk) == EXPECTED_RELATIONSHIPS
    and not approved_fk.duplicated(IDENTITY).any(),
    "Invalid approved relationship register."
)

require(
    len(cardinality) == 110
    and not cardinality.duplicated(IDENTITY).any(),
    "Invalid cardinality register."
)

require(
    len(type_mapping) == EXPECTED_COLUMNS
    and not type_mapping.duplicated(
        ["Table_Name", "Column_Name"]
    ).any(),
    "Invalid column type mapping."
)

require(
    set(manifest["Business_Process"])
    == set(DEPARTMENTS),
    "Department names differ from configuration."
)

department_map = manifest.set_index(
    "Table_Name"
)["Business_Process"].to_dict()

record_map = manifest.set_index(
    "Table_Name"
)["Record_Count"].to_dict()

primary_key_map = manifest.set_index(
    "Table_Name"
)["Primary_Key"].to_dict()

expected_tables = set(manifest["Table_Name"])

expected_relationships = set(
    approved_fk[IDENTITY].itertuples(
        index=False,
        name=None
    )
)

cardinality_map = {
    (
        row.Parent_Table,
        row.Parent_Key,
        row.Child_Table,
        row.Foreign_Key
    ): row.Observed_Cardinality

    for row in cardinality.itertuples(index=False)
}

logical_type_map = {
    (row.Table_Name, row.Column_Name):
        row.Validated_Source_Type

    for row in type_mapping.itertuples(index=False)
}

entity_ids = {
    table: safe_identifier(table)
    for table in expected_tables
}

require(
    len(set(entity_ids.values()))
    == len(expected_tables),
    "Mermaid entity identifier collision."
)


# ============================================================
# 5. EXTRACT SQLITE DATABASE STRUCTURE
# ============================================================

table_inventory = []
relationship_inventory = []
attribute_inventory = []
table_columns = {}

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

try:

    connection.execute("PRAGMA query_only = ON")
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

    audit_tables = {
        "audit_project_metadata",
        "audit_data_loading",
        "audit_database_validation"
    }

    require(
        actual_tables == expected_tables | audit_tables,
        "Database table inventory mismatch."
    )

    for table in sorted(expected_tables):

        qt = sql_quote(table)

        schema = connection.execute(
            f"PRAGMA main.table_info({qt})"
        ).fetchall()

        foreign_keys = connection.execute(
            f"PRAGMA main.foreign_key_list({qt})"
        ).fetchall()

        declared_pk = [
            row[1] for row in schema
            if row[5] > 0
        ]

        require(
            declared_pk == [primary_key_map[table]],
            f"Primary-key mismatch: {table}"
        )

        expected_schema = type_mapping[
            type_mapping["Table_Name"] == table
        ].sort_values("Column_Position")

        require(
            [row[1] for row in schema]
            == list(expected_schema["Column_Name"]),
            f"Column identity mismatch: {table}"
        )

        require(
            [row[2].upper() for row in schema]
            == list(
                expected_schema["SQLite_Type"]
                .astype(str)
                .str.upper()
            ),
            f"SQLite type mismatch: {table}"
        )

        fk_columns = {
            row[3] for row in foreign_keys
        }

        attributes = []

        for cid, name, dtype, notnull, default, pk in schema:

            roles = []

            if pk > 0:
                roles.append("PK")

            if name in fk_columns:
                roles.append("FK")

            attribute = {
                "Table_Name": table,
                "Business_Process": department_map[table],
                "Column_Position": cid,
                "Column_Name": name,
                "SQLite_Type": dtype,
                "Logical_Type": logical_type_map[
                    (table, name)
                ],
                "Key_Role": ", ".join(roles),
                "Nullable": not bool(notnull or pk)
            }

            attributes.append(attribute)
            attribute_inventory.append(attribute)

        attribute_ids = [
            safe_identifier(a["Column_Name"])
            for a in attributes
        ]

        require(
            len(set(attribute_ids))
            == len(attribute_ids),
            f"Mermaid attribute collision: {table}"
        )

        table_columns[table] = attributes

        table_inventory.append({
            "Table_Name": table,
            "Business_Process": department_map[table],
            "Primary_Key": primary_key_map[table],
            "Column_Count": len(schema),
            "Manifest_Record_Count": int(record_map[table]),
            "Foreign_Key_Count": len(foreign_keys),
            "Department_Color": DEPARTMENTS[
                department_map[table]
            ]["color"]
        })

        for fk in foreign_keys:

            (
                fk_id,
                sequence,
                parent_table,
                child_key,
                parent_key,
                on_update,
                on_delete,
                match_type
            ) = fk

            require(
                sequence == 0,
                "Unexpected composite foreign key."
            )

            require(
                parent_table in expected_tables,
                "Unexpected foreign-key parent table."
            )

            identity = (
                parent_table,
                parent_key,
                table,
                child_key
            )

            require(
                identity in cardinality_map,
                f"Missing cardinality evidence: {identity}"
            )

            child_attribute = next(
                a for a in attributes
                if a["Column_Name"] == child_key
            )

            relationship_inventory.append({
                "Parent_Table": parent_table,
                "Parent_Key": parent_key,
                "Child_Table": table,
                "Foreign_Key": child_key,
                "Parent_Department": (
                    department_map[parent_table]
                ),
                "Child_Department": department_map[table],
                "Cross_Department": (
                    department_map[parent_table]
                    != department_map[table]
                ),
                "Observed_Cardinality": (
                    cardinality_map[identity]
                ),
                "Child_Key_Nullable": (
                    child_attribute["Nullable"]
                ),
                "On_Update": on_update,
                "On_Delete": on_delete,
                "Implemented_In_SQLite": True
            })

    integrity_passed = (
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    fk_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

finally:

    connection.close()


# ============================================================
# 6. RECONCILE EXTRACTED DATABASE STRUCTURE
# ============================================================

tables_df = pd.DataFrame(table_inventory)

attributes_df = pd.DataFrame(
    attribute_inventory
)

relationships_df = pd.DataFrame(
    relationship_inventory
)

actual_relationships = set(
    relationships_df[IDENTITY].itertuples(
        index=False,
        name=None
    )
)

require(
    len(tables_df) == EXPECTED_TABLES,
    "Unexpected business table count."
)

require(
    len(attributes_df) == EXPECTED_COLUMNS,
    "Unexpected attribute count."
)

require(
    len(relationships_df)
    == EXPECTED_RELATIONSHIPS,
    "Unexpected implemented relationship count."
)

require(
    actual_relationships == expected_relationships,
    "Implemented relationships differ from metadata."
)

require(
    integrity_passed and not fk_violations,
    "Database integrity validation failed."
)

for department, config in DEPARTMENTS.items():

    count = int(
        (
            tables_df["Business_Process"]
            == department
        ).sum()
    )

    require(
        count == config["expected_tables"],
        f"Unexpected table count: {department}"
    )

cross_department_df = relationships_df[
    relationships_df["Cross_Department"]
].copy()

require(
    len(cross_department_df)
    == EXPECTED_CROSS_RELATIONSHIPS,
    "Unexpected cross-department relationship count."
)

print("\nDATABASE STRUCTURE VALIDATED")
print("-" * 72)

print(f"Business tables: {len(tables_df)}")
print(f"Attributes: {len(attributes_df)}")
print(f"Implemented relationships: {len(relationships_df)}")
print(f"Cross-department relationships: {len(cross_department_df)}")


# ============================================================
# 7. MERMAID GENERATION FUNCTIONS
# ============================================================

diagram_results = []


def entity_definition(table, detail="keys"):

    attributes = table_columns[table]

    if detail == "keys":

        displayed = [
            a for a in attributes
            if a["Key_Role"]
        ]

    elif detail == "full":

        displayed = attributes

    else:

        raise ValueError("Invalid detail level.")

    lines = [
        f"    {entity_ids[table]} {{"
    ]

    for attribute in displayed:

        dtype = mermaid_type(
            attribute["SQLite_Type"]
        )

        name = safe_identifier(
            attribute["Column_Name"]
        )

        role = attribute["Key_Role"]

        logical_type = str(
            attribute["Logical_Type"]
        ).replace('"', "'")

        nullable = (
            "nullable"
            if attribute["Nullable"]
            else "not null"
        )

        comment = (
            f"{logical_type}; {nullable}"
        )

        line = f"        {dtype} {name}"

        if role:
            line += f" {role}"

        line += f' "{comment}"'

        lines.append(line)

    lines.append("    }")

    return lines


def relationship_definition(row):

    parent = entity_ids[
        row["Parent_Table"]
    ]

    child = entity_ids[
        row["Child_Table"]
    ]

    # Cardinality represents the permitted FK structure.
    #
    # A nullable child FK permits zero or one parent.
    # A required child FK permits exactly one parent.
    #
    # Child uniqueness is not inferred from observed data.

    parent_marker = (
        "|o"
        if row["Child_Key_Nullable"]
        else "||"
    )

    child_marker = "o{"

    relationship_style = (
        "--"
        if row["Foreign_Key"]
        == primary_key_map[row["Child_Table"]]
        else ".."
    )

    observed = str(
        row["Observed_Cardinality"]
    ).lower()

    if "one-to-one" in observed:
        observed_label = "observed 1-to-1"

    elif "one-to-many" in observed:
        observed_label = "observed 1-to-many"

    else:
        observed_label = "observed cardinality"

    label = (
        f'{row["Foreign_Key"]}; {observed_label}'
    ).replace('"', "'")

    return (
        f"    {parent} "
        f"{parent_marker}"
        f"{relationship_style}"
        f"{child_marker} "
        f'{child} : "{label}"'
    )


def generate_erd(
    tables,
    relationships,
    full_detail_tables=None
):

    full_detail_tables = (
        full_detail_tables or set()
    )

    lines = [
        "erDiagram",
        "    direction LR"
    ]

    for table in sorted(tables):

        detail = (
            "full"
            if table in full_detail_tables
            else "keys"
        )

        lines.extend(
            entity_definition(
                table,
                detail=detail
            )
        )

        lines.append("")

    for relationship in relationships:

        require(
            relationship["Parent_Table"] in tables
            and relationship["Child_Table"] in tables,
            "Diagram relationship endpoint missing."
        )

        lines.append(
            relationship_definition(relationship)
        )

    return "\n".join(lines)


# ============================================================
# 8. EXPORT MERMAID AND MARKDOWN FILES
# ============================================================

def export_diagram(
    folder_name,
    filename,
    title,
    mermaid_source,
    table_count,
    relationship_count,
    description
):

    folder = ERD_DIR / folder_name

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    mmd_path = folder / f"{filename}.mmd"
    md_path = folder / f"{filename}.md"

    mmd_path.write_text(
        mermaid_source + "\n",
        encoding="utf-8"
    )

    markdown = [
        f"# {title}",
        "",
        description,
        "",
        "| Architecture metric | Value |",
        "|---|---:|",
        f"| Business tables represented | {table_count} |",
        f"| Physical relationships represented | {relationship_count} |",
        "",
        "## Diagram",
        "",
        "```mermaid",
        mermaid_source,
        "```",
        "",
        "## Interpretation",
        "",
        "- PK identifies a declared primary key.",
        "- FK identifies an implemented foreign key.",
        "- Attribute types show physical SQLite storage.",
        "- Attribute comments show validated logical types.",
        "- Relationship labels include observed cardinality.",
        "- Crow's-foot markers describe permitted FK structure.",
        "- Observed uniqueness is not an enforced constraint.",
        "",
        "## Governance",
        "",
        "Only implemented SQLite foreign keys are included.",
        "Recovered and unresolved candidates are excluded.",
        "",
        "The diagrams document technical structure, not",
        "independently confirmed business semantics."
    ]

    md_path.write_text(
        "\n".join(markdown),
        encoding="utf-8"
    )

    mmd_valid = (
        mmd_path.is_file()
        and mmd_path.stat().st_size > 0
        and mmd_path.read_text(
            encoding="utf-8"
        ).strip() == mermaid_source.strip()
    )

    md_valid = (
        md_path.is_file()
        and md_path.stat().st_size > 0
        and mermaid_source in md_path.read_text(
            encoding="utf-8"
        )
    )

    diagram_results.append({
        "Diagram_Name": filename,
        "Title": title,
        "Description": description,
        "Business_Tables_Represented": table_count,
        "Relationships_Represented": relationship_count,
        "Mermaid_File": str(
            mmd_path.relative_to(ERD_DIR).as_posix()
        ),
        "Markdown_File": str(
            md_path.relative_to(ERD_DIR).as_posix()
        ),
        "Mermaid_Source_Valid": mmd_valid,
        "Markdown_Embedding_Valid": md_valid,
        "Visual_Rendering_Tested": False,
        "Generation_Passed": mmd_valid and md_valid
    })

    print(f"Generated: {filename}")


# ============================================================
# 9. DIAGRAM 01 — ENTERPRISE ARCHITECTURE
# ============================================================

print("\nGENERATING MERMAID DIAGRAMS")
print("-" * 72)

architecture_lines = [
    "flowchart TB",
    (
        '    DB["Enterprise Business Health Intelligence'
        '<br/>82 business tables'
        '<br/>922 attributes'
        '<br/>2,270,230 records"]'
    )
]

for index, (department, config) in enumerate(
    DEPARTMENTS.items(),
    start=1
):

    subset = tables_df[
        tables_df["Business_Process"] == department
    ]

    records = int(
        subset["Manifest_Record_Count"].sum()
    )

    node_id = f"D{index}"

    label = (
        f'{config["short"]}'
        f'<br/>{len(subset)} tables'
        f'<br/>{records:,} records'
    )

    architecture_lines.append(
        f'    {node_id}["{label}"]'
    )

    architecture_lines.append(
        f"    DB --- {node_id}"
    )

    architecture_lines.append(
        f'    style {node_id} '
        f'fill:{config["color"]},'
        f'stroke:{config["color"]},'
        'color:#ffffff'
    )

architecture_lines.append(
    "    style DB "
    "fill:#1E293B,"
    "stroke:#1E293B,"
    "color:#ffffff"
)

export_diagram(
    "01_Enterprise_Architecture",
    "01_enterprise_architecture",
    "Enterprise Database Architecture",
    "\n".join(architecture_lines),
    82,
    0,
    "High-level architecture of six business areas."
)


# ============================================================
# 10. DIAGRAM 02 — ENTERPRISE PHYSICAL ERD
# ============================================================

physical_source = generate_erd(
    expected_tables,
    relationship_inventory
)

export_diagram(
    "02_Enterprise_Physical_ERD",
    "02_enterprise_physical_erd",
    "Enterprise Physical Entity-Relationship Diagram",
    physical_source,
    82,
    98,
    (
        "Complete implemented business-table architecture. "
        "Primary and foreign keys are displayed for readability."
    )
)


# ============================================================
# 11. DIAGRAMS 03–08 — DEPARTMENTAL ERDS
# ============================================================

for department, config in DEPARTMENTS.items():

    department_tables = {
        table for table in expected_tables
        if department_map[table] == department
    }

    internal_relationships = [
        row for row in relationship_inventory
        if row["Parent_Table"] in department_tables
        and row["Child_Table"] in department_tables
    ]

    external_relationships = [
        row for row in relationship_inventory
        if (
            (row["Parent_Table"] in department_tables)
            !=
            (row["Child_Table"] in department_tables)
        )
    ]

    external_tables = set()

    for row in external_relationships:

        external_tables.add(
            row["Parent_Table"]
        )

        external_tables.add(
            row["Child_Table"]
        )

    external_tables -= department_tables

    displayed_tables = (
        department_tables | external_tables
    )

    displayed_relationships = (
        internal_relationships
        + external_relationships
    )

    mermaid_source = generate_erd(
        displayed_tables,
        displayed_relationships,
        full_detail_tables=department_tables
    )

    description = (
        f'{len(department_tables)} departmental tables, '
        f'{len(external_tables)} external dependency tables, '
        f'{len(internal_relationships)} internal relationships '
        f'and {len(external_relationships)} cross-department '
        'relationships. All local attributes are displayed.'
    )

    export_diagram(
        config["folder"],
        config["folder"].lower() + "_erd",
        config["short"] + " — ERD",
        mermaid_source,
        len(displayed_tables),
        len(displayed_relationships),
        description
    )


# ============================================================
# 12. DIAGRAM 09 — CROSS-DEPARTMENT ERD
# ============================================================

cross_records = cross_department_df.to_dict(
    orient="records"
)

cross_tables = (
    set(cross_department_df["Parent_Table"])
    | set(cross_department_df["Child_Table"])
)

cross_source = generate_erd(
    cross_tables,
    cross_records
)

export_diagram(
    "09_Cross_Department",
    "09_cross_department_relationships",
    "Enterprise Cross-Department Relationships",
    cross_source,
    len(cross_tables),
    len(cross_records),
    (
        "Physical foreign-key relationships connecting "
        "different business areas."
    )
)


# ============================================================
# 13. DEPARTMENTAL CONNECTIVITY ASSESSMENT
# ============================================================

connectivity_results = []

for department, config in DEPARTMENTS.items():

    subset = tables_df[
        tables_df["Business_Process"] == department
    ]

    internal = relationships_df[
        (
            relationships_df["Parent_Department"]
            == department
        )
        &
        (
            relationships_df["Child_Department"]
            == department
        )
    ]

    incoming = cross_department_df[
        cross_department_df["Child_Department"]
        == department
    ]

    outgoing = cross_department_df[
        cross_department_df["Parent_Department"]
        == department
    ]

    connected_departments = (
        set(incoming["Parent_Department"])
        | set(outgoing["Child_Department"])
    )

    connectivity_results.append({
        "Business_Process": department,
        "Business_Tables": len(subset),
        "Business_Columns": int(
            subset["Column_Count"].sum()
        ),
        "Manifest_Records": int(
            subset["Manifest_Record_Count"].sum()
        ),
        "Internal_Relationships": len(internal),
        "Incoming_Cross_Department_Relationships": (
            len(incoming)
        ),
        "Outgoing_Cross_Department_Relationships": (
            len(outgoing)
        ),
        "Connected_Departments": len(
            connected_departments
        ),
        "Connected_Department_Names": " | ".join(
            sorted(connected_departments)
        )
    })

connectivity_df = pd.DataFrame(
    connectivity_results
)

diagrams_df = pd.DataFrame(
    diagram_results
)


# ============================================================
# 14. GENERATE OFFLINE HTML TECHNICAL REPORT
# ============================================================

html_path = ERD_DIR / "enterprise_architecture.html"

department_cards = []

for department, config in DEPARTMENTS.items():

    subset = tables_df[
        tables_df["Business_Process"] == department
    ]

    department_cards.append(
        f"""
        <div class="department"
             style="border-top:5px solid {config['color']}">
            <h3>{html_text(config['short'])}</h3>
            <strong>{len(subset)} tables</strong>
            <p>{int(subset['Manifest_Record_Count'].sum()):,}
            records</p>
        </div>
        """
    )

table_html = tables_df.to_html(
    index=False,
    classes="inventory",
    escape=True
)

attribute_html = attributes_df.to_html(
    index=False,
    classes="inventory",
    escape=True
)

relationship_html = relationships_df.to_html(
    index=False,
    classes="inventory",
    escape=True
)

connectivity_html = connectivity_df.to_html(
    index=False,
    classes="inventory",
    escape=True
)

diagram_links = []

for row in diagram_results:

    diagram_links.append(
        f"""
        <tr>
            <td>{html_text(row['Title'])}</td>
            <td>
                <a href="{html_text(row['Markdown_File'])}">
                    Markdown
                </a>
            </td>
            <td>
                <a href="{html_text(row['Mermaid_File'])}">
                    Mermaid source
                </a>
            </td>
        </tr>
        """
    )

html_report = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Enterprise Database Architecture</title>

<style>

* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    font-family: Arial, sans-serif;
    background: #F1F5F9;
    color: #1E293B;
}}

header {{
    background: #1E3A5F;
    color: white;
    padding: 36px 5%;
}}

header h1 {{
    margin: 0 0 12px 0;
    font-size: 30px;
}}

header p {{
    margin: 6px 0;
    color: #E2E8F0;
}}

main {{
    width: 92%;
    max-width: 1600px;
    margin: 30px auto;
}}

section {{
    background: white;
    padding: 24px;
    margin-bottom: 24px;
    border-radius: 10px;
    border: 1px solid #E2E8F0;
}}

h2 {{
    color: #1E3A5F;
    margin-top: 0;
}}

.metrics {{
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(180px, 1fr));
    gap: 15px;
}}

.metric {{
    padding: 20px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}}

.metric strong {{
    display: block;
    font-size: 28px;
    color: #1E3A5F;
    margin-bottom: 8px;
}}

.departments {{
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
}}

.department {{
    padding: 20px;
    background: #F8FAFC;
    border-radius: 6px;
}}

.department h3 {{
    font-size: 16px;
    margin-top: 0;
}}

.table-wrapper {{
    overflow-x: auto;
    max-height: 600px;
    overflow-y: auto;
}}

table {{
    border-collapse: collapse;
    width: 100%;
    font-size: 13px;
}}

th {{
    background: #1E3A5F;
    color: white;
    padding: 12px;
    text-align: left;
    position: sticky;
    top: 0;
}}

td {{
    padding: 10px;
    border-bottom: 1px solid #E2E8F0;
}}

tr:nth-child(even) {{
    background: #F8FAFC;
}}

input {{
    width: 100%;
    padding: 12px;
    margin-bottom: 18px;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
}}

a {{
    color: #2563EB;
}}

footer {{
    text-align: center;
    padding: 24px;
    color: #64748B;
}}

</style>

<script>

function filterTable(inputId, sectionId) {{

    const input = document.getElementById(inputId);

    const query = input.value.toLowerCase();

    const rows = document
        .getElementById(sectionId)
        .querySelectorAll("tbody tr");

    rows.forEach(row => {{

        row.style.display =
            row.textContent.toLowerCase().includes(query)
            ? ""
            : "none";

    }});

}}

</script>
</head>

<body>

<header>

<h1>Enterprise Business Health Intelligence</h1>

<p>Database Architecture and Relational Documentation</p>

<p>Stage 4.6 | Python, SQLite and Mermaid</p>

</header>

<main>

<section>

<h2>Enterprise Architecture Overview</h2>

<div class="metrics">

<div class="metric">
<strong>82</strong>
Business Tables
</div>

<div class="metric">
<strong>922</strong>
Attributes
</div>

<div class="metric">
<strong>2,270,230</strong>
Business Records
</div>

<div class="metric">
<strong>98</strong>
Implemented Foreign Keys
</div>

<div class="metric">
<strong>21</strong>
Cross-Department Relationships
</div>

<div class="metric">
<strong>6</strong>
Business Areas
</div>

</div>

</section>

<section>

<h2>Departmental Architecture</h2>

<div class="departments">
{"".join(department_cards)}
</div>

</section>

<section>

<h2>Entity-Relationship Diagram Catalogue</h2>

<p>Mermaid diagrams render directly on GitHub.
The links below provide their source files.</p>

<table>

<thead>
<tr>
<th>Diagram</th>
<th>Documentation</th>
<th>Source</th>
</tr>
</thead>

<tbody>
{"".join(diagram_links)}
</tbody>

</table>

</section>

<section id="tables">

<h2>Enterprise Table Inventory</h2>

<input id="tableSearch"
       placeholder="Search tables or departments..."
       onkeyup="filterTable('tableSearch','tables')">

<div class="table-wrapper">
{table_html}
</div>

</section>

<section id="attributes">

<h2>Enterprise Attribute Inventory</h2>

<input id="attributeSearch"
       placeholder="Search columns, tables or types..."
       onkeyup="filterTable('attributeSearch','attributes')">

<div class="table-wrapper">
{attribute_html}
</div>

</section>

<section id="relationships">

<h2>Implemented Relationship Inventory</h2>

<input id="relationshipSearch"
       placeholder="Search relationships..."
       onkeyup="filterTable(
           'relationshipSearch','relationships'
       )">

<div class="table-wrapper">
{relationship_html}
</div>

</section>

<section>

<h2>Departmental Connectivity</h2>

<div class="table-wrapper">
{connectivity_html}
</div>

</section>

<section>

<h2>Relationship Governance</h2>

<p>98 implemented foreign keys are documented.</p>

<p>12 recovered relationships awaiting business approval
and 91 unresolved candidates are excluded.</p>

<p>Observed cardinality does not establish permanent
business constraints.</p>

<p>Record counts are sourced from the certified manifest.</p>

<p>Business semantics and financial KPI validity require
separate analytical validation.</p>

</section>

</main>

<footer>
Enterprise Business Health Intelligence |
Technical Architecture Documentation
</footer>

</body>
</html>
"""

html_path.write_text(
    html_report,
    encoding="utf-8"
)

html_generated = (
    html_path.is_file()
    and html_path.stat().st_size > 0
)


# ============================================================
# 15. GENERATE ERD README
# ============================================================

documentation = [
    "# Enterprise Database Architecture",
    "",
    "## Overview",
    "",
    "Automated relational architecture documentation",
    "generated from the validated SQLite database",
    "using Python and Mermaid.",
    "",
    "| Architecture metric | Value |",
    "|---|---:|",
    "| Business tables | 82 |",
    "| Business attributes | 922 |",
    "| Business records | 2,270,230 |",
    "| Implemented foreign keys | 98 |",
    "| Internal relationships | 77 |",
    "| Cross-department relationships | 21 |",
    "| Business areas | 6 |",
    "",
    "## Enterprise Architecture",
    "",
    "```mermaid",
    "\n".join(architecture_lines),
    "```",
    "",
    "## Diagram Catalogue",
    "",
    "| Diagram | Documentation | Mermaid source |",
    "|---|---|---|"
]

for row in diagram_results:

    documentation.append(
        f'| {row["Title"]} '
        f'| [View ERD]({row["Markdown_File"]}) '
        f'| [Source]({row["Mermaid_File"]}) |'
    )

documentation.extend([
    "",
    "## Departmental Connectivity",
    "",
    "| Department | Tables | Internal FK | Incoming FK | Outgoing FK |",
    "|---|---:|---:|---:|---:|"
])

for row in connectivity_results:

    documentation.append(
        f'| {row["Business_Process"]} '
        f'| {row["Business_Tables"]} '
        f'| {row["Internal_Relationships"]} '
        f'| {row["Incoming_Cross_Department_Relationships"]} '
        f'| {row["Outgoing_Cross_Department_Relationships"]} |'
    )

documentation.extend([
    "",
    "## Interactive Technical Documentation",
    "",
    "Open `enterprise_architecture.html` locally",
    "in a web browser to search the database schema,",
    "attributes and implemented relationships.",
    "",
    "## Diagram Conventions",
    "",
    "- PK: Declared primary key.",
    "- FK: Implemented foreign key.",
    "- Attribute types: Physical SQLite storage types.",
    "- Attribute comments: Validated logical data types.",
    "- Cardinality labels: Observed data relationships.",
    "- Crow's-foot markers: Permitted FK structure.",
    "",
    "## Relationship Governance",
    "",
    "Only 98 implemented relationships are included.",
    "",
    "The 12 recovered relationships awaiting business",
    "approval and 91 unresolved candidates are excluded.",
    "",
    "Observed uniqueness is not a declared constraint.",
    "",
    "## Reproducibility",
    "",
    "```powershell",
    "python 04_SQL/ETL/07_enterprise_erd_generation.py",
    "```",
    "",
    "No Graphviz installation is required.",
    "",
    "## Limitations",
    "",
    "The enterprise ERD displays key attributes only.",
    "Departmental ERDs display all local attributes",
    "and relevant external key attributes.",
    "",
    "Mermaid rendering and visual readability require",
    "manual review in a compatible viewer.",
    "",
    "The diagrams do not independently establish",
    "business semantics or analytical aggregation safety."
])

readme_path = ERD_DIR / "README.md"

readme_path.write_text(
    "\n".join(documentation),
    encoding="utf-8"
)

readme_generated = (
    readme_path.is_file()
    and readme_path.stat().st_size > 0
)


# ============================================================
# 16. FINAL VALIDATION CONTROLS
# ============================================================

internal_count = int(
    connectivity_df[
        "Internal_Relationships"
    ].sum()
)

incoming_count = int(
    connectivity_df[
        "Incoming_Cross_Department_Relationships"
    ].sum()
)

outgoing_count = int(
    connectivity_df[
        "Outgoing_Cross_Department_Relationships"
    ].sum()
)

mermaid_count = int(
    diagrams_df["Mermaid_Source_Valid"].sum()
)

markdown_count = int(
    diagrams_df["Markdown_Embedding_Valid"].sum()
)

diagram_count = int(
    diagrams_df["Generation_Passed"].sum()
)

overall_passed = all([
    len(tables_df) == 82,
    len(attributes_df) == 922,
    len(relationships_df) == 98,
    actual_relationships == expected_relationships,
    len(cross_department_df) == 21,
    len(connectivity_df) == 6,
    internal_count == 77,
    incoming_count == 21,
    outgoing_count == 21,
    diagram_count == 9,
    mermaid_count == 9,
    markdown_count == 9,
    html_generated,
    readme_generated,
    integrity_passed,
    len(fk_violations) == 0
])


# ============================================================
# 17. EXPORT VALIDATION REPORTS
# ============================================================

reports = {
    "39_erd_table_inventory.csv": tables_df,
    "40_erd_relationship_inventory.csv": relationships_df,
    "41_departmental_connectivity.csv": connectivity_df,
    "42_erd_validation_results.csv": diagrams_df
}

for filename, dataframe in reports.items():

    dataframe.to_csv(
        VALIDATION / filename,
        index=False
    )

attributes_df.to_csv(
    ERD_DIR / "enterprise_attribute_inventory.csv",
    index=False
)


# ============================================================
# 18. GENERATE FINAL SUMMARY
# ============================================================

summary = f"""
============================================================
ENTERPRISE ERD GENERATION SUMMARY
STAGE 4.6
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

TECHNOLOGY ENVIRONMENT
------------------------------------------------------------
Implementation: Python + SQLite + Mermaid
Graphviz required: False
Additional desktop software required: False

DATABASE ARCHITECTURE
------------------------------------------------------------
Database: {DATABASE.name}
Business tables extracted: {len(tables_df)}
Business attributes extracted: {len(attributes_df)}
Manifest business records: {manifest["Record_Count"].sum():,}
Business areas: {len(connectivity_df)}
Implemented relationships: {len(relationships_df)}
Relationship definitions reconciled: {actual_relationships == expected_relationships}
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(fk_violations)}

DEPARTMENTAL CONNECTIVITY
------------------------------------------------------------
Internal relationships: {internal_count}
Cross-department relationships: {len(cross_department_df)}
Incoming cross-department references: {incoming_count}
Outgoing cross-department references: {outgoing_count}

RELATIONSHIP GOVERNANCE
------------------------------------------------------------
Implemented relationships included: 98
Recovered relationships excluded: 12
Unresolved relationships excluded: 91
Additional constraints created: 0

DIAGRAM GENERATION
------------------------------------------------------------
Expected diagrams: 9
Diagrams generated: {diagram_count}
Mermaid source files generated: {mermaid_count}
Markdown diagram files generated: {markdown_count}
Total diagram files: {mermaid_count + markdown_count}
Offline HTML report generated: {html_generated}
ERD README generated: {readme_generated}
Attribute inventory generated: True
Mermaid visual rendering tested: False
Manual visual review required: True

QUALITY CONTROL
------------------------------------------------------------
Database modified: False
Business records inserted: 0
Business records deleted: 0

FINAL ASSESSMENT
------------------------------------------------------------
Overall ERD source generation passed: {overall_passed}

============================================================
"""

summary_path = (
    VALIDATION / "43_erd_generation_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print("ERD source files generated successfully.")
print(f"Diagram directory: {ERD_DIR}")
print(f"HTML report: {html_path}")
print(f"Validation directory: {VALIDATION}")

if not overall_passed:
    raise SystemExit(1)