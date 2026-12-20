"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Stage 4.7.3.4
Script 20A - Sales Precision Script Correction

Purpose:
    Generate a corrected version of Script 20 while
    preserving the original implementation and
    previous failed execution evidence.

Version: 1.1
"""

import ast
import re
import sqlite3
import hashlib
import shutil

from pathlib import Path
from datetime import datetime


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL_DIR = ROOT / "04_SQL" / "ETL"

VALIDATION_DIR = ROOT / "04_SQL" / "Validation"

DATABASE = (
    ROOT
    / "04_SQL"
    / "Database"
    / "enterprise_business_health.db"
)

ORIGINAL_SCRIPT = (
    ETL_DIR
    / "20_sales_precision_and_aggregation.py"
)

REVISED_SCRIPT = (
    ETL_DIR
    / "20_sales_precision_and_aggregation_v1_1.py"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE_DIR = (
    VALIDATION_DIR
    / "Archive"
    / f"script20_failed_{RUN_ID}"
)

EXPECTED_DATABASE_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)


# ==========================================================
# 2. SUPPORT FUNCTIONS
# ==========================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def heading(title):

    print("\n" + "=" * 76)
    print(title)
    print("=" * 76)


# ==========================================================
# 3. INITIAL VERIFICATION
# ==========================================================

heading(
    "SCRIPT 20 - CONTROLLED SCHEMA CORRECTION"
)

print(f"Run ID: {RUN_ID}")

if not ORIGINAL_SCRIPT.is_file():

    raise FileNotFoundError(
        f"Original script not found:\n{ORIGINAL_SCRIPT}"
    )

if not DATABASE.is_file():

    raise FileNotFoundError(
        f"Production database not found:\n{DATABASE}"
    )

if REVISED_SCRIPT.exists():

    raise FileExistsError(
        f"Revised script already exists:\n{REVISED_SCRIPT}\n"
        "Review or rename the existing revised script "
        "before running this utility again."
    )

original_script_hash = sha256_file(
    ORIGINAL_SCRIPT
)

database_hash_before = sha256_file(
    DATABASE
)

if database_hash_before != EXPECTED_DATABASE_HASH:

    raise RuntimeError(
        "Production database checksum does not match "
        "the certified sales production database."
    )

print("PASS: Original Script 20 located")
print("PASS: Production database located")
print("PASS: Production checksum verified")


# ==========================================================
# 4. VERIFY ACTUAL DATABASE SCHEMA
# ==========================================================

heading(
    "SOURCE DATABASE SCHEMA VERIFICATION"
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
        "SalesOrderLineID",
        "ItemID",
        "QuantityShipped"
    },

    "SalesReturnLine": {
        "SalesReturnLineID",
        "ShipmentLineID",
        "ItemID",
        "QuantityReturned"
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

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True
)

try:

    connection.execute(
        "PRAGMA query_only = ON"
    )

    for table, required_columns in required_schema.items():

        actual_columns = {

            row[1]

            for row in connection.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()

        }

        missing_columns = (
            required_columns - actual_columns
        )

        if missing_columns:

            raise RuntimeError(
                f"Missing columns in {table}: "
                f"{sorted(missing_columns)}"
            )

        print(
            f"PASS: {table} "
            f"({len(required_columns)} required columns)"
        )

finally:

    connection.close()


# ==========================================================
# 5. READ ORIGINAL SCRIPT
# ==========================================================

heading(
    "ORIGINAL SCRIPT ANALYSIS"
)

source = ORIGINAL_SCRIPT.read_text(
    encoding="utf-8-sig"
)

ast.parse(source)

print(
    f"Original script lines: "
    f"{len(source.splitlines()):,}"
)

print("PASS: Original Python syntax")


# ==========================================================
# 6. CORRECT SINGLE-TABLE SQL QUERIES
# ==========================================================

heading(
    "SQL QUANTITY REFERENCE CORRECTION"
)

quantity_mapping = {

    "shipmentline": "QuantityShipped",

    "salesreturnline": "QuantityReturned"
}

# Locate triple-quoted SQL strings without relying
# on exact indentation or line breaks.

sql_pattern = re.compile(
    r'(?P<quote>"""|\'\'\')'
    r'(?P<body>.*?)'
    r'(?P=quote)',
    flags=re.DOTALL
)

correction_records = []

manual_review = []


def correct_sql(match):

    quote = match.group("quote")

    sql = match.group("body")

    if not re.search(
        r"\bSELECT\b",
        sql,
        flags=re.IGNORECASE
    ):

        return match.group(0)

    if not re.search(
        r"\bQuantity\b",
        sql,
        flags=re.IGNORECASE
    ):

        return match.group(0)

    # Restrict automatic correction to queries
    # containing one FROM table and no JOIN.

    source_tables = re.findall(

        r'\bFROM\s+["`\[]?'
        r'([A-Za-z_][A-Za-z0-9_]*)'
        r'["`\]]?',

        sql,

        flags=re.IGNORECASE
    )

    if not source_tables:

        return match.group(0)

    relevant_tables = [

        table

        for table in source_tables

        if table.lower() in quantity_mapping

    ]

    if not relevant_tables:

        return match.group(0)

    if (
        len(source_tables) != 1
        or re.search(
            r"\bJOIN\b",
            sql,
            flags=re.IGNORECASE
        )
    ):

        manual_review.append(sql)

        return match.group(0)

    # Avoid changing explicit output aliases or
    # quoted text literals automatically.

    if re.search(
        r"\bAS\s+[\"`\[]?Quantity\b",
        sql,
        flags=re.IGNORECASE
    ):

        manual_review.append(sql)

        return match.group(0)

    if re.search(
        r"'[^']*\bQuantity\b[^']*'",
        sql,
        flags=re.IGNORECASE
    ):

        manual_review.append(sql)

        return match.group(0)

    table = source_tables[0]

    replacement = quantity_mapping[
        table.lower()
    ]

    corrected_sql, count = re.subn(

        r"\bQuantity\b",

        replacement,

        sql,

        flags=re.IGNORECASE
    )

    if count:

        correction_records.append({

            "Table": table,

            "Original_Column": "Quantity",

            "Corrected_Column": replacement,

            "References_Corrected": count,

            "Original_SQL": sql.strip(),

            "Corrected_SQL": corrected_sql.strip()

        })

    return quote + corrected_sql + quote


revised_source = sql_pattern.sub(
    correct_sql,
    source
)

if manual_review:

    print(
        "\nSQL queries requiring manual review:"
    )

    for query in manual_review:

        print(query)

    raise RuntimeError(
        "Ambiguous SQL queries detected. "
        "No revised script has been created."
    )

if not correction_records:

    raise RuntimeError(
        "No incorrect quantity references were located. "
        "The original script requires manual inspection."
    )

for record in correction_records:

    print("\nPASS: SQL query corrected")

    print(
        f"Table: {record['Table']}"
    )

    print(
        f"Column: "
        f"{record['Original_Column']} -> "
        f"{record['Corrected_Column']}"
    )

    print(
        f"References corrected: "
        f"{record['References_Corrected']}"
    )

    print(
        record["Corrected_SQL"]
    )

corrected_tables = {

    record["Table"].lower()

    for record in correction_records

}

if "shipmentline" not in corrected_tables:

    raise RuntimeError(
        "The confirmed ShipmentLine error "
        "was not corrected."
    )

total_corrections = sum(

    record["References_Corrected"]

    for record in correction_records

)


# ==========================================================
# 7. UPDATE VERSION IDENTIFICATION
# ==========================================================

heading(
    "SCRIPT VERSION UPDATE"
)

revised_source = re.sub(

    r"(?im)(Version\s*:\s*)1\.0\b",

    r"\g<1>1.1",

    revised_source
)

revised_source = re.sub(

    r'(["\']Version["\']\s*:\s*["\'])'
    r'1\.0(["\'])',

    r"\g<1>1.1\g<2>",

    revised_source
)

revised_source = revised_source.replace(

    "20_sales_precision_and_aggregation.py",

    "20_sales_precision_and_aggregation_v1_1.py"
)

print("PASS: Revised script identification")


# ==========================================================
# 8. VALIDATE REVISED PYTHON SYNTAX
# ==========================================================

heading(
    "REVISED SCRIPT SYNTAX VALIDATION"
)

ast.parse(
    revised_source
)

compile(

    revised_source,

    str(REVISED_SCRIPT),

    "exec"
)

print("PASS: Abstract syntax tree validation")

print("PASS: Python compilation validation")


# ==========================================================
# 9. ARCHIVE PREVIOUS EXECUTION EVIDENCE
# ==========================================================

heading(
    "PREVIOUS EXECUTION ARCHIVING"
)

ARCHIVE_DIR.mkdir(

    parents=True,

    exist_ok=False
)

archived_files = 0

for path in sorted(
    VALIDATION_DIR.iterdir()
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
            ARCHIVE_DIR / path.name
        )

        shutil.copy2(
            path,
            destination
        )

        if sha256_file(path) != sha256_file(destination):

            raise RuntimeError(
                f"Archive checksum mismatch: {path.name}"
            )

        archived_files += 1

        print(
            f"PASS: Archived {path.name}"
        )

shutil.copy2(

    ORIGINAL_SCRIPT,

    ARCHIVE_DIR / ORIGINAL_SCRIPT.name
)

if sha256_file(
    ARCHIVE_DIR / ORIGINAL_SCRIPT.name
) != original_script_hash:

    raise RuntimeError(
        "Archived original script checksum mismatch."
    )

print("PASS: Original script archived")


# ==========================================================
# 10. SAVE COMPLETE REVISED SCRIPT
# ==========================================================

heading(
    "REVISED SCRIPT GENERATION"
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

if saved_source != revised_source:

    raise RuntimeError(
        "Saved revised script does not match "
        "the validated source."
    )

compile(

    saved_source,

    str(REVISED_SCRIPT),

    "exec"
)

print("PASS: Complete revised Script 20 created")

print(
    f"Revised script lines: "
    f"{len(saved_source.splitlines()):,}"
)


# ==========================================================
# 11. FINAL PRESERVATION VALIDATION
# ==========================================================

heading(
    "FINAL PRESERVATION VALIDATION"
)

database_hash_after = sha256_file(
    DATABASE
)

original_script_hash_after = sha256_file(
    ORIGINAL_SCRIPT
)

database_unchanged = (
    database_hash_before
    == database_hash_after
)

original_script_unchanged = (
    original_script_hash
    == original_script_hash_after
)

if not database_unchanged:

    raise RuntimeError(
        "Production database checksum changed."
    )

if not original_script_unchanged:

    raise RuntimeError(
        "Original Script 20 checksum changed."
    )

print("PASS: Production database unchanged")

print("PASS: Original Script 20 unchanged")


# ==========================================================
# 12. CORRECTION REPORT
# ==========================================================

report_lines = [

    "=" * 76,

    "SCRIPT 20 VERSION 1.1 CORRECTION REPORT",

    "=" * 76,

    f"Run ID: {RUN_ID}",

    f"Source tables verified: {len(required_schema)}",

    f"SQL queries corrected: {len(correction_records)}",

    f"Quantity references corrected: {total_corrections}",

    f"Previous reports archived: {archived_files}",

    "Python syntax validation passed: True",

    f"Original script unchanged: {original_script_unchanged}",

    f"Production database unchanged: {database_unchanged}",

    f"Production SHA256: {database_hash_after}",

    f"Original script SHA256: {original_script_hash}",

    f"Revised script SHA256: {sha256_file(REVISED_SCRIPT)}",

    f"Archive directory: {ARCHIVE_DIR}",

    f"Revised script: {REVISED_SCRIPT}",

    "Runtime analytical validation completed: False",

    "Stage 4.7.3.4 technically completed: False",

    "Ready to execute revised Script 20: True",

    "Status: PASSED - VERSION 1.1 CREATED",

    "=" * 76

]

report = "\n".join(
    report_lines
)

report_path = (

    ARCHIVE_DIR

    / "script20_correction_report.txt"
)

report_path.write_text(

    report,

    encoding="utf-8"
)

print("\n" + report)

print(
    f"\nCorrection report saved:\n{report_path}"
)