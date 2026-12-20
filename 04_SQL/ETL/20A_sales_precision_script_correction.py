"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Stage 4.7.3.4
Script 20A - Final Sales Precision Script Correction

Version: 2.0

Objectives:
    1. Identify the original analytical script.
    2. Verify the production database.
    3. Confirm the required source columns.
    4. Correct invalid SQL quantity references.
    5. Validate corrected SQL statements.
    6. Preserve previous execution evidence.
    7. Generate corrected analytical Script 20.
    8. Confirm production database preservation.
"""

import ast
import re
import io
import csv
import shutil
import sqlite3
import hashlib
import tokenize

from pathlib import Path
from datetime import datetime


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL = ROOT / "04_SQL" / "ETL"

VALIDATION = ROOT / "04_SQL" / "Validation"

DATABASE = (
    ROOT
    / "04_SQL"
    / "Database"
    / "enterprise_business_health.db"
)

REVISED_SCRIPT = (
    ETL
    / "20_sales_precision_and_aggregation_v2_0.py"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    VALIDATION
    / "Archive"
    / f"script20_final_correction_{RUN_ID}"
)

EXPECTED_DATABASE_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

CURRENT_SCRIPT = Path(
    __file__
).resolve()

CORRECTIONS = []

CONTROLS = []


# ==========================================================
# 2. SUPPORT FUNCTIONS
# ==========================================================

def heading(title):

    print("\n" + "=" * 80)

    print(title)

    print("=" * 80)


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def check(description, condition):

    passed = bool(condition)

    CONTROLS.append({

        "Control": description,

        "Status": (
            "PASS"
            if passed
            else "FAIL"
        )

    })

    print(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{description}"
    )

    if not passed:

        raise RuntimeError(description)


def get_columns(connection, table):

    return {

        row[1]

        for row in connection.execute(
            f'PRAGMA table_info("{table}")'
        ).fetchall()

    }


# ==========================================================
# 3. INITIAL PROJECT VALIDATION
# ==========================================================

heading(
    "SCRIPT 20A - FINAL CONTROLLED CORRECTION"
)

print(f"Run ID: {RUN_ID}")

check(
    "Project directory exists",
    ROOT.is_dir()
)

check(
    "ETL directory exists",
    ETL.is_dir()
)

check(
    "Validation directory exists",
    VALIDATION.is_dir()
)

check(
    "Production database exists",
    DATABASE.is_file()
)

check(
    "Version 2.0 output does not already exist",
    not REVISED_SCRIPT.exists()
)

database_hash_before = sha256_file(
    DATABASE
)

check(
    "Production database checksum verified",
    database_hash_before
    == EXPECTED_DATABASE_HASH
)


# ==========================================================
# 4. IDENTIFY THE ACTUAL ANALYTICAL SCRIPT
# ==========================================================

heading(
    "ANALYTICAL SCRIPT IDENTIFICATION"
)

candidate_names = [

    "20_sales_precision_and_aggregation.py",

    "20_sales_precision_and_aggregation_v1_1.py",

    "20A_sales_precision_script_correction.py"

]

candidates = []

for filename in candidate_names:

    path = ETL / filename

    if not path.is_file():

        continue

    if path.resolve() == CURRENT_SCRIPT:

        continue

    source = path.read_text(
        encoding="utf-8-sig"
    )

    line_count = len(
        source.splitlines()
    )

    # Identify the analytical implementation
    # by its actual contents, not filename.

    indicators = [

        "def rows(" in source,

        "Monthly invoice reconciliation" in source,

        "Annual order monetary reconciliation" in source,

        "FROM ShipmentLine" in source,

        "253_sales_precision_validation_summary.txt"
        in source

    ]

    score = sum(indicators)

    print(
        f"\nCandidate: {path.name}"
    )

    print(
        f"Lines: {line_count:,}"
    )

    print(
        f"Analytical indicators: "
        f"{score}/{len(indicators)}"
    )

    if score == len(indicators):

        candidates.append({

            "Path": path,

            "Source": source,

            "Lines": line_count,

            "Score": score

        })


check(
    "At least one analytical script identified",
    len(candidates) > 0
)

# Prefer the original analytical script.
# Otherwise use the first verified candidate.

selected = candidates[0]

ORIGINAL_SCRIPT = selected["Path"]

source = selected["Source"]

original_hash = sha256_file(
    ORIGINAL_SCRIPT
)

print(
    f"\nSelected analytical script:\n"
    f"{ORIGINAL_SCRIPT}"
)

print(
    f"Original lines: "
    f"{selected['Lines']:,}"
)

ast.parse(source)

check(
    "Original analytical Python syntax valid",
    True
)


# ==========================================================
# 5. VERIFY ACTUAL DATABASE SCHEMA
# ==========================================================

heading(
    "DATABASE SCHEMA VERIFICATION"
)

connection = sqlite3.connect(

    DATABASE.resolve().as_uri()
    + "?mode=ro",

    uri=True
)

try:

    connection.execute(
        "PRAGMA query_only = ON"
    )

    required_schema = {

        "SalesOrderLine": {

            "SalesOrderLineID",

            "SalesOrderID",

            "ItemID",

            "Quantity",

            "LineTotal"

        },

        "ShipmentLine": {

            "ShipmentLineID",

            "ShipmentID",

            "SalesOrderLineID",

            "ItemID",

            "QuantityShipped",

            "ExtendedStandardCost"

        },

        "SalesReturnLine": {

            "SalesReturnLineID",

            "SalesReturnID",

            "ShipmentLineID",

            "ItemID",

            "QuantityReturned",

            "ExtendedStandardCost"

        },

        "Item": {

            "ItemID",

            "ItemType",

            "UnitOfMeasure"

        },

        "CreditMemo": {

            "CreditMemoID",

            "OriginalSalesInvoiceID",

            "SubTotal",

            "FreightCreditAmount",

            "TaxAmount",

            "GrandTotal"

        },

        "CreditMemoLine": {

            "CreditMemoLineID",

            "CreditMemoID",

            "Quantity",

            "LineTotal"

        },

        "CustomerRefund": {

            "CustomerRefundID",

            "CreditMemoID",

            "Amount"

        },

        "ServiceBillingLine": {

            "ServiceBillingLineID",

            "ServiceEngagementID",

            "BilledHours",

            "HourlyRate",

            "LineAmount"

        },

        "ServiceTimeEntry": {

            "ServiceTimeEntryID",

            "ServiceEngagementID",

            "BillableHours",

            "NonBillableHours",

            "ExtendedCost"

        },

        "SalesCommissionPayment": {

            "SalesCommissionPaymentID",

            "GrossAccrualAmount",

            "AdjustmentAmount",

            "NetPaymentAmount"

        },

        "SalesCommissionPaymentLine": {

            "SalesCommissionPaymentLineID",

            "SalesCommissionPaymentID",

            "SourceDocumentType",

            "SourceDocumentID",

            "SourceLineID",

            "Amount"

        }

    }

    for table, expected_columns in (
        required_schema.items()
    ):

        actual_columns = get_columns(
            connection,
            table
        )

        missing_columns = (
            expected_columns
            - actual_columns
        )

        check(

            f"{table}: required columns present "
            f"(missing: {sorted(missing_columns)})",

            not missing_columns

        )

    check(

        "ShipmentLine uses QuantityShipped",

        "QuantityShipped"
        in get_columns(
            connection,
            "ShipmentLine"
        )

    )

    check(

        "SalesReturnLine uses QuantityReturned",

        "QuantityReturned"
        in get_columns(
            connection,
            "SalesReturnLine"
        )

    )


    # ======================================================
    # 6. VALIDATE CORRECT SOURCE QUERIES
    # ======================================================

    heading(
        "CORRECT SOURCE QUERY VALIDATION"
    )

    verified_queries = {

        "Shipment quantity":

            """
            SELECT
                SalesOrderLineID,
                QuantityShipped
            FROM ShipmentLine
            """,

        "Shipment item quantity":

            """
            SELECT
                ShipmentLineID,
                ItemID,
                QuantityShipped
            FROM ShipmentLine
            """,

        "Returned quantity":

            """
            SELECT
                ShipmentLineID,
                QuantityReturned
            FROM SalesReturnLine
            """,

        "Ordered quantity":

            """
            SELECT
                SalesOrderLineID,
                ItemID,
                Quantity
            FROM SalesOrderLine
            """,

        "Credit memo quantity":

            """
            SELECT
                CreditMemoLineID,
                Quantity
            FROM CreditMemoLine
            """

    }

    for description, query in (
        verified_queries.items()
    ):

        connection.execute(
            query
        ).fetchone()

        check(
            f"{description}: SQL query executable",
            True
        )


    # ======================================================
    # 7. TOKENISE ORIGINAL PYTHON SOURCE
    # ======================================================

    heading(
        "SQL SOURCE CORRECTION"
    )

    tokens = list(

        tokenize.generate_tokens(

            io.StringIO(
                source
            ).readline

        )

    )

    source_lines = source.splitlines(
        keepends=True
    )

    line_offsets = [0]

    for line in source_lines:

        line_offsets.append(

            line_offsets[-1]
            + len(line)

        )

    replacements = []

    unresolved_queries = []

    mapping = {

        "shipmentline": "QuantityShipped",

        "salesreturnline": "QuantityReturned"

    }


    # ======================================================
    # 8. CORRECT SQL STRING REFERENCES
    # ======================================================

    for token in tokens:

        if token.type != tokenize.STRING:

            continue

        raw_string = token.string

        try:

            sql = ast.literal_eval(
                raw_string
            )

        except (
            ValueError,
            SyntaxError
        ):

            continue

        if not isinstance(
            sql,
            str
        ):

            continue

        if not re.match(

            r"^\s*SELECT\b",

            sql,

            flags=re.IGNORECASE

        ):

            continue

        if not re.search(

            r"\bQuantity\b",

            sql,

            flags=re.IGNORECASE

        ):

            continue

        source_tables = re.findall(

            r'\bFROM\s+["`\[]?'
            r'([A-Za-z_][A-Za-z0-9_]*)'
            r'["`\]]?',

            sql,

            flags=re.IGNORECASE

        )

        relevant_tables = [

            table

            for table in source_tables

            if table.lower() in mapping

        ]

        if not relevant_tables:

            continue

        # Do not guess the meaning of Quantity
        # in complex multi-table SQL statements.

        if (

            len(source_tables) != 1

            or re.search(

                r"\bJOIN\b",

                sql,

                flags=re.IGNORECASE

            )

        ):

            unresolved_queries.append({

                "Line": token.start[0],

                "SQL": sql

            })

            continue

        table = source_tables[0]

        correct_column = mapping[
            table.lower()
        ]

        # Protect SQL literals and explicit aliases.

        if re.search(

            r"'[^']*\bQuantity\b[^']*'",

            sql,

            flags=re.IGNORECASE

        ) or re.search(

            r"\bAS\s+[\"`\[]?Quantity\b",

            sql,

            flags=re.IGNORECASE

        ):

            unresolved_queries.append({

                "Line": token.start[0],

                "SQL": sql

            })

            continue

        corrected_sql, count = re.subn(

            r"\bQuantity\b",

            correct_column,

            sql,

            flags=re.IGNORECASE

        )

        if count == 0:

            continue

        # Validate the actual corrected SQL
        # against the read-only production database.

        try:

            connection.execute(

                "EXPLAIN QUERY PLAN "
                + corrected_sql

            ).fetchall()

        except sqlite3.Error as error:

            raise RuntimeError(

                f"Corrected SQL failed validation "
                f"at line {token.start[0]}:\n"
                f"{corrected_sql}\n"
                f"{error}"

            ) from error

        start_line, start_column = (
            token.start
        )

        end_line, end_column = (
            token.end
        )

        start_offset = (

            line_offsets[start_line - 1]

            + start_column

        )

        end_offset = (

            line_offsets[end_line - 1]

            + end_column

        )

        replacements.append({

            "Start": start_offset,

            "End": end_offset,

            "Replacement": repr(
                corrected_sql
            )

        })

        CORRECTIONS.append({

            "Source_Line": start_line,

            "Table": table,

            "Original_Column": "Quantity",

            "Corrected_Column": correct_column,

            "References_Corrected": count,

            "SQL_Validation": "PASS",

            "Original_SQL": sql.strip(),

            "Corrected_SQL": corrected_sql.strip()

        })

        print(

            f"\nPASS: SQL corrected "
            f"at line {start_line}"

        )

        print(
            f"Table: {table}"
        )

        print(
            f"Quantity -> {correct_column}"
        )

        print(
            corrected_sql.strip()
        )


    # ======================================================
    # 9. CHECK UNRESOLVED SQL REFERENCES
    # ======================================================

    if unresolved_queries:

        print(
            "\nSQL queries requiring manual review:"
        )

        for record in unresolved_queries:

            print(
                f"\nLine: {record['Line']}"
            )

            print(
                record["SQL"]
            )

    check(

        "No ambiguous quantity queries remain "
        "among inspected SQL strings",

        len(unresolved_queries) == 0

    )

    corrected_tables = {

        record["Table"].lower()

        for record in CORRECTIONS

    }

    check(

        "Confirmed ShipmentLine SQL error corrected",

        "shipmentline" in corrected_tables

    )

    check(

        "At least one SQL correction performed",

        len(CORRECTIONS) > 0

    )

    check(

        "Database connection performed no changes",

        connection.total_changes == 0

    )

finally:

    connection.close()


# ==========================================================
# 10. GENERATE CORRECTED SOURCE
# ==========================================================

heading(
    "CORRECTED ANALYTICAL SCRIPT GENERATION"
)

revised_source = source

# Apply changes from the end of the file
# to preserve earlier source offsets.

for replacement in sorted(

    replacements,

    key=lambda item: item["Start"],

    reverse=True

):

    revised_source = (

        revised_source[
            :replacement["Start"]
        ]

        + replacement["Replacement"]

        + revised_source[
            replacement["End"]:
        ]

    )


# ==========================================================
# 11. UPDATE VERSION INFORMATION
# ==========================================================

revised_source = re.sub(

    r"(?im)(Version\s*:\s*)"
    r"(?:1\.0|1\.1)\b",

    r"\g<1>2.0",

    revised_source

)

revised_source = re.sub(

    r'(["\']Version["\']\s*:\s*["\'])'
    r'(?:1\.0|1\.1)(["\'])',

    r"\g<1>2.0\g<2>",

    revised_source

)

for filename in candidate_names:

    revised_source = revised_source.replace(

        filename,

        REVISED_SCRIPT.name

    )

check(

    "Corrected source differs from original",

    revised_source != source

)


# ==========================================================
# 12. PYTHON SYNTAX VALIDATION
# ==========================================================

heading(
    "REVISED PYTHON SYNTAX VALIDATION"
)

ast.parse(
    revised_source
)

compile(

    revised_source,

    str(REVISED_SCRIPT),

    "exec"

)

check(
    "Corrected Python AST validation",
    True
)

check(
    "Corrected Python compilation",
    True
)


# ==========================================================
# 13. ARCHIVE PREVIOUS EXECUTION EVIDENCE
# ==========================================================

heading(
    "HISTORICAL EXECUTION ARCHIVING"
)

ARCHIVE.mkdir(

    parents=True,

    exist_ok=False

)

archived_files = 0

for path in sorted(
    VALIDATION.iterdir()
):

    if not path.is_file():

        continue

    prefix = path.name.split(
        "_",
        1
    )[0]

    if not prefix.isdigit():

        continue

    report_number = int(prefix)

    if 239 <= report_number <= 255:

        destination = (

            ARCHIVE
            / path.name

        )

        shutil.copy2(

            path,

            destination

        )

        check(

            f"Archived report verified: "
            f"{path.name}",

            sha256_file(path)
            == sha256_file(destination)

        )

        archived_files += 1


# Preserve all identified analytical candidates.

for candidate in candidates:

    path = candidate["Path"]

    destination = (
        ARCHIVE / path.name
    )

    shutil.copy2(

        path,

        destination

    )

    check(

        f"Analytical source archived: "
        f"{path.name}",

        sha256_file(path)
        == sha256_file(destination)

    )


# ==========================================================
# 14. SAVE CORRECTED SCRIPT
# ==========================================================

heading(
    "SAVE SCRIPT 20 VERSION 2.0"
)

with REVISED_SCRIPT.open(

    "x",

    encoding="utf-8"

) as file:

    file.write(
        revised_source
    )

saved_source = REVISED_SCRIPT.read_text(
    encoding="utf-8"
)

check(

    "Saved source matches validated source",

    saved_source == revised_source

)

compile(

    saved_source,

    str(REVISED_SCRIPT),

    "exec"

)

check(
    "Saved Python script compiles",
    True
)

print(
    f"\nCorrected analytical script:\n"
    f"{REVISED_SCRIPT}"
)


# ==========================================================
# 15. FINAL DATABASE PRESERVATION
# ==========================================================

heading(
    "DATABASE AND SOURCE PRESERVATION"
)

database_hash_after = sha256_file(
    DATABASE
)

original_hash_after = sha256_file(
    ORIGINAL_SCRIPT
)

check(

    "Production database unchanged",

    database_hash_before
    == database_hash_after

)

check(

    "Original analytical script unchanged",

    original_hash
    == original_hash_after

)


# ==========================================================
# 16. EXPORT CORRECTION REGISTER
# ==========================================================

correction_file = (

    ARCHIVE

    / "script20_sql_correction_register.csv"

)

with correction_file.open(

    "w",

    newline="",

    encoding="utf-8-sig"

) as file:

    writer = csv.DictWriter(

        file,

        fieldnames=[

            "Source_Line",

            "Table",

            "Original_Column",

            "Corrected_Column",

            "References_Corrected",

            "SQL_Validation",

            "Original_SQL",

            "Corrected_SQL"

        ]

    )

    writer.writeheader()

    writer.writerows(
        CORRECTIONS
    )


# ==========================================================
# 17. EXPORT VALIDATION CONTROLS
# ==========================================================

controls_file = (

    ARCHIVE

    / "script20_correction_controls.csv"

)

with controls_file.open(

    "w",

    newline="",

    encoding="utf-8-sig"

) as file:

    writer = csv.DictWriter(

        file,

        fieldnames=[

            "Control",

            "Status"

        ]

    )

    writer.writeheader()

    writer.writerows(
        CONTROLS
    )


# ==========================================================
# 18. FINAL CORRECTION SUMMARY
# ==========================================================

total_controls = len(
    CONTROLS
)

passed_controls = sum(

    record["Status"] == "PASS"

    for record in CONTROLS

)

failed_controls = (

    total_controls

    - passed_controls

)

total_references = sum(

    record["References_Corrected"]

    for record in CORRECTIONS

)

summary = [

    "=" * 80,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "SCRIPT 20A - FINAL CORRECTION SUMMARY",

    "=" * 80,

    f"Run ID: {RUN_ID}",

    f"Original analytical script: "
    f"{ORIGINAL_SCRIPT.name}",

    f"Revised analytical script: "
    f"{REVISED_SCRIPT.name}",

    "",

    f"Source tables verified: "
    f"{len(required_schema)}",

    f"SQL queries corrected: "
    f"{len(CORRECTIONS)}",

    f"Quantity references corrected: "
    f"{total_references}",

    f"Historical reports archived: "
    f"{archived_files}",

    "",

    f"Validation controls assessed: "
    f"{total_controls}",

    f"Validation controls passed: "
    f"{passed_controls}",

    f"Validation controls failed: "
    f"{failed_controls}",

    "",

    "Corrected SQL validation passed: True",

    "Python syntax validation passed: True",

    "Original analytical script unchanged: True",

    "Production database unchanged: True",

    f"Production SHA256: "
    f"{database_hash_after}",

    f"Revised script SHA256: "
    f"{sha256_file(REVISED_SCRIPT)}",

    "",

    "Runtime analytical validation completed: False",

    "Stage 4.7.3.4 technically completed: False",

    "Ready to execute Script 20 Version 2.0: True",

    "",

    f"Archive directory: {ARCHIVE}",

    f"Revised script: {REVISED_SCRIPT}",

    "",

    "Status: PASSED - VERSION 2.0 CREATED",

    "=" * 80

]

summary_text = "\n".join(
    summary
)

summary_file = (

    ARCHIVE

    / "script20_final_correction_summary.txt"

)

summary_file.write_text(

    summary_text,

    encoding="utf-8"

)

print(
    "\n" + summary_text
)

print(

    f"\nCorrection register:\n"
    f"{correction_file}"

)

print(

    f"\nValidation controls:\n"
    f"{controls_file}"

)

print(

    f"\nCorrection summary:\n"
    f"{summary_file}"

)