"""
Enterprise Business Health Intelligence

Stage 4.7.4.3.1
Procurement SQL Preimplementation Assessment

Script: 25_procurement_sql_preimplementation.py
Version: 1.0

Objectives:
    1. Verify previous procurement certification.
    2. Validate database schema and relationships.
    3. Assess exact monetary conversion.
    4. Identify analytical join and fan-out risks.
    5. Independently reconcile procurement measures.
    6. Assess financial integration.
    7. Define procurement SQL analytical views.

Production database policy:
    Read-only access.
    No database modifications.
    No production view creation.
    No premature KPI certification.
"""

from pathlib import Path
from decimal import Decimal, getcontext, ROUND_HALF_UP
from collections import defaultdict, Counter
from datetime import datetime
import sqlite3
import hashlib
import csv
import json
import shutil
import traceback
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = (
    SQL_ROOT / "Database" /
    "enterprise_business_health.db"
)

VALIDATION = SQL_ROOT / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

PREVIOUS_CERTIFICATE = (
    VALIDATION /
    "315_procurement_metric_definition_certificate.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    SQL_ROOT / "Database" / "Backups" /
    "Procurement_Preimplementation_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_TABLES = {
    "Supplier": (110, 17, "SupplierID"),
    "PurchaseRequisition": (25364, 13, "RequisitionID"),
    "PurchaseOrder": (18832, 10, "PurchaseOrderID"),
    "PurchaseOrderLine": (24842, 8, "POLineID"),
    "GoodsReceipt": (27683, 7, "GoodsReceiptID"),
    "GoodsReceiptLine": (29597, 7, "GoodsReceiptLineID"),
    "PurchaseInvoice": (40204, 13, "PurchaseInvoiceID"),
    "PurchaseInvoiceLine": (40648, 10, "PILineID"),
    "DisbursementPayment": (40127, 10, "DisbursementID")
}

MONETARY_FIELDS = {
    "PurchaseRequisition": [
        "EstimatedUnitCost"
    ],
    "PurchaseOrder": [
        "OrderTotal"
    ],
    "PurchaseOrderLine": [
        "UnitCost",
        "LineTotal"
    ],
    "GoodsReceiptLine": [
        "ExtendedStandardCost"
    ],
    "PurchaseInvoice": [
        "SubTotal",
        "TaxAmount",
        "GrandTotal"
    ],
    "PurchaseInvoiceLine": [
        "UnitCost",
        "LineTotal"
    ],
    "DisbursementPayment": [
        "Amount"
    ]
}

ZERO = Decimal("0")
CENT = Decimal("0.01")
HUNDRED = Decimal("100")
SQLITE_MAX = 9223372036854775807

START = time.perf_counter()

CONTROLS = []
EXCEPTIONS = []
REPORTS = {}
LOG = []
METRICS = {}

connection = None
previous_run = ""
before_hash = ""
after_hash = ""
overall_passed = False


# ============================================================
# 2. SUPPORTING FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)
    LOG.append(line)


def section(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def require(name, condition, details="", fatal=True):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(f"{'PASS' if passed else 'FAIL'}: {name}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Validation",
            "Description": name,
            "Details": str(details)
        })

        if fatal:
            raise RuntimeError(name)


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Review",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })


def missing(value):

    return value is None or str(value).strip() == ""


def dec(value):

    if missing(value):
        raise ValueError("Missing required numeric value")

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError(f"Invalid numeric value: {value}")

    return result


def minor(value):

    amount = dec(value)

    if amount != amount.quantize(CENT):
        raise ValueError(
            f"Monetary value exceeds two decimals: {value}"
        )

    return int(amount * HUNDRED)


def pct(numerator, denominator):

    if denominator == 0:
        return None

    return (
        Decimal(numerator) /
        Decimal(denominator) *
        HUNDRED
    ).quantize(Decimal("0.000001"))


def qi(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def sql_minor(expression):

    return (
        f"CAST(ROUND(CAST({expression} AS REAL) "
        f"* 100, 0) AS INTEGER)"
    )


def query(sql, parameters=()):

    return [
        dict(row)
        for row in connection.execute(
            sql,
            parameters
        )
    ]


def scalar(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def save_report(filename, records, columns=None):

    records = list(records)

    if columns is None:

        columns = (
            list(records[0])
            if records
            else ["Run_ID", "Status"]
        )

    path = ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(records)

    REPORTS[filename] = path

    log(
        f"REPORT: {filename} | "
        f"{len(records):,} records"
    )


def reconcile(
    records,
    measure,
    actual,
    expected,
    interpretation=""
):

    passed = actual == expected

    records.append({
        "Run_ID": RUN_ID,
        "Measure": measure,
        "Previous_Value": expected,
        "Independent_SQL_Value": actual,
        "Difference": actual - expected,
        "Status": "PASS" if passed else "FAIL",
        "Interpretation": interpretation
    })

    require(
        f"Reconciliation: {measure}",
        passed,
        f"Expected={expected}; Actual={actual}",
        fatal=False
    )


# ============================================================
# 3. MAIN ASSESSMENT
# ============================================================

try:

    section("PROCUREMENT SQL PREIMPLEMENTATION")

    log(f"Run ID: {RUN_ID}")

    # --------------------------------------------------------
    # 3.1 Previous certification and evidence verification
    # --------------------------------------------------------

    section("PREVIOUS CERTIFICATION VERIFICATION")

    require(
        "Production database exists",
        DATABASE.is_file()
    )

    require(
        "Previous procurement certificate exists",
        PREVIOUS_CERTIFICATE.is_file()
    )

    before_hash = sha256(DATABASE)

    require(
        "Production database matches certified checksum",
        before_hash == EXPECTED_HASH,
        before_hash
    )

    previous = json.loads(
        PREVIOUS_CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    previous_run = previous["Run_ID"]

    for flag in [
        "Technical_Validation_Passed",
        "Stage_4_7_4_2_Technically_Completed",
        "Ready_For_Procurement_SQL_Preimplementation",
        "Production_Unchanged"
    ]:

        require(
            f"Previous certificate: {flag}",
            previous.get(flag) is True
        )

    require(
        "Previous certificate has no failed controls",
        previous["Validation_Controls_Failed"] == 0
    )

    require(
        "Previous certificate has no critical exceptions",
        previous["Critical_Exceptions"] == 0
    )

    require(
        "Previous certificate production checksum",
        previous["Production_SHA256_After"]
        == before_hash
    )

    require(
        "Previous certificate records zero certified KPIs",
        previous["Procurement_KPIs_Certified"] == 0
    )

    previous_metrics = previous["Diagnostic_Metrics"]

    evidence = []

    previous_certificate_hash = sha256(
        PREVIOUS_CERTIFICATE
    )

    report_hashes = previous[
        "Validation_Report_SHA256"
    ]

    require(
        "Previous report checksum register is populated",
        bool(report_hashes)
    )

    expected_previous_reports = set(range(294, 315))

    actual_previous_reports = {
        int(Path(name).name.split("_", 1)[0])
        for name in report_hashes
    }

    require(
        "Previous report number coverage",
        actual_previous_reports
        == expected_previous_reports
    )

    for filename, expected_hash in report_hashes.items():

        path = VALIDATION / Path(filename).name

        require(
            f"Previous report exists: {filename}",
            path.is_file()
        )

        actual_hash = sha256(path)

        require(
            f"Previous report checksum: {filename}",
            actual_hash == expected_hash.upper()
        )

        evidence.append({
            "Run_ID": RUN_ID,
            "Previous_Run_ID": previous_run,
            "Evidence_File": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS"
        })

    previous_controls = read_csv(
        VALIDATION /
        "312_procurement_metric_validation_controls.csv"
    )

    require(
        "Previous control count reconciles",
        len(previous_controls)
        == previous["Validation_Controls_Assessed"]
    )

    require(
        "Previous control success count reconciles",
        sum(
            r["Status"] == "PASS"
            for r in previous_controls
        ) == previous["Validation_Controls_Passed"]
    )

    require(
        "Previous controls have consistent run lineage",
        all(
            r["Run_ID"] == previous_run
            for r in previous_controls
        )
    )

    require(
        "All previous controls passed",
        all(
            r["Status"] == "PASS"
            for r in previous_controls
        )
    )

    shutil.copy2(
        PREVIOUS_CERTIFICATE,
        ARCHIVE / (
            "previous_" +
            PREVIOUS_CERTIFICATE.name
        )
    )

    save_report(
        "317_procurement_sql_prerequisites.csv",
        evidence
    )

    # --------------------------------------------------------
    # 3.2 Database integrity and actual schema
    # --------------------------------------------------------

    section("DATABASE AND SCHEMA VERIFICATION")

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    require(
        "Read-only connection enabled",
        scalar("PRAGMA query_only") == 1
    )

    require(
        "SQLite integrity check",
        scalar("PRAGMA integrity_check") == "ok"
    )

    require(
        "Foreign key integrity",
        not query("PRAGMA foreign_key_check")
    )

    schema_report = []
    table_report = []
    schemas = {}

    for table, specification in EXPECTED_TABLES.items():

        expected_rows, expected_columns, key = specification

        columns = query(
            f"PRAGMA table_info({qi(table)})"
        )

        schemas[table] = {
            row["name"] for row in columns
        }

        actual_rows = scalar(
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

        require(
            f"{table}: record count",
            actual_rows == expected_rows,
            actual_rows
        )

        require(
            f"{table}: column count",
            len(columns) == expected_columns
        )

        primary_keys = [
            row["name"]
            for row in columns
            if row["pk"] > 0
        ]

        require(
            f"{table}: primary key declaration",
            primary_keys == [key]
        )

        require(
            f"{table}: primary key uniqueness",
            scalar(
                f"SELECT COUNT(DISTINCT {qi(key)}) "
                f"FROM {qi(table)}"
            ) == actual_rows
        )

        table_report.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Record_Count": actual_rows,
            "Column_Count": len(columns),
            "Primary_Key": key,
            "Status": "PASS"
        })

        for column in columns:

            schema_report.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Position": column["cid"] + 1,
                "Column_Name": column["name"],
                "SQLite_Type": column["type"],
                "Primary_Key": column["pk"] > 0,
                "Not_Null": bool(column["notnull"]),
                "Monetary_Field": (
                    column["name"]
                    in MONETARY_FIELDS.get(table, [])
                )
            })

    require(
        "Procurement record coverage",
        sum(r["Record_Count"] for r in table_report)
        == 247407
    )

    require(
        "Procurement attribute coverage",
        len(schema_report) == 95
    )

    existing_views = query(
        """
        SELECT name, sql
        FROM sqlite_master
        WHERE type = 'view'
        ORDER BY name
        """
    )

    finance_views = [
        row for row in existing_views
        if row["name"].startswith("vw_fin_")
    ]

    sales_views = [
        row for row in existing_views
        if row["name"].startswith("vw_sales_")
    ]

    procurement_views = [
        row for row in existing_views
        if row["name"].startswith("vw_prc_")
    ]

    require(
        "Eight finance views preserved",
        len(finance_views) == 8
    )

    require(
        "Twenty sales views preserved",
        len(sales_views) == 20
    )

    require(
        "No premature procurement views exist",
        len(procurement_views) == 0
    )

    save_report(
        "318_procurement_sql_table_inventory.csv",
        table_report
    )

    save_report(
        "319_procurement_sql_attribute_inventory.csv",
        schema_report
    )

    # --------------------------------------------------------
    # 3.3 Exact monetary conversion
    # --------------------------------------------------------

    section("SQL MONETARY PRECISION ASSESSMENT")

    precision_report = []
    total_monetary_values = 0

    for table, fields in MONETARY_FIELDS.items():

        primary_key = EXPECTED_TABLES[table][2]

        for field in fields:

            require(
                f"{table}.{field}: source field exists",
                field in schemas[table]
            )

            expression = sql_minor(qi(field))

            rows = query(
                f"""
                SELECT
                    {qi(primary_key)} AS RecordID,
                    {qi(field)} AS SourceValue,
                    {expression} AS SQLMinor
                FROM {qi(table)}
                """
            )

            mismatches = 0
            null_values = 0
            exact_total = 0
            absolute_total = 0
            maximum_scale = 0
            mismatch_examples = []

            for row in rows:

                value = row["SourceValue"]

                if missing(value):

                    null_values += 1

                    if row["SQLMinor"] is not None:
                        mismatches += 1

                    continue

                expected_minor = minor(value)

                maximum_scale = max(
                    maximum_scale,
                    max(
                        0,
                        -dec(value).as_tuple().exponent
                    )
                )

                exact_total += expected_minor
                absolute_total += abs(expected_minor)

                if row["SQLMinor"] != expected_minor:

                    mismatches += 1

                    if len(mismatch_examples) < 5:

                        mismatch_examples.append(
                            str(row["RecordID"])
                        )

            require(
                f"{table}.{field}: exact row conversion",
                mismatches == 0,
                mismatches
            )

            require(
                f"{table}.{field}: integer aggregation capacity",
                absolute_total <= SQLITE_MAX
            )

            sql_total = scalar(
                f"""
                SELECT COALESCE(SUM({expression}), 0)
                FROM {qi(table)}
                """
            )

            require(
                f"{table}.{field}: SQL aggregation reconciles",
                sql_total == exact_total
            )

            populated = len(rows) - null_values

            total_monetary_values += populated

            precision_report.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Name": field,
                "Proposed_Minor_Column": field + "Minor",
                "SQLite_Expression": expression,
                "Record_Count": len(rows),
                "Populated_Values": populated,
                "Null_Values": null_values,
                "Maximum_Observed_Scale": maximum_scale,
                "Minor_Unit_Multiplier": 100,
                "Exact_Decimal_Minor_Sum": exact_total,
                "SQLite_Minor_Sum": sql_total,
                "Absolute_Minor_Sum": absolute_total,
                "Conversion_Mismatches": mismatches,
                "Mismatch_Examples": "|".join(
                    mismatch_examples
                ),
                "Status": "PASS",
                "Business_Approved": False
            })

    require(
        "Eleven monetary fields validated",
        len(precision_report) == 11
    )

    save_report(
        "320_procurement_sql_monetary_precision.csv",
        precision_report
    )

    METRICS["Monetary_Fields_Validated"] = len(
        precision_report
    )

    METRICS["Monetary_Values_Validated"] = (
        total_monetary_values
    )

    # --------------------------------------------------------
    # 3.4 Declared and undeclared relationships
    # --------------------------------------------------------

    section("PROCUREMENT RELATIONSHIP ASSESSMENT")

    declared_relationships = set()

    business_tables = [
        row["name"]
        for row in query(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
              AND name NOT LIKE 'audit_%'
            """
        )
    ]

    for child in business_tables:

        foreign_keys = query(
            f"PRAGMA foreign_key_list({qi(child)})"
        )

        for row in foreign_keys:

            parent = row["table"]

            if (
                child in EXPECTED_TABLES
                or parent in EXPECTED_TABLES
            ):

                declared_relationships.add((
                    parent,
                    row["to"],
                    child,
                    row["from"]
                ))

    analytical_relationships = {
        (
            "Supplier",
            "SupplierID",
            "PurchaseOrder",
            "SupplierID"
        ),
        (
            "PurchaseRequisition",
            "RequisitionID",
            "PurchaseOrder",
            "RequisitionID"
        ),
        (
            "PurchaseRequisition",
            "RequisitionID",
            "PurchaseOrderLine",
            "RequisitionID"
        ),
        (
            "PurchaseOrder",
            "PurchaseOrderID",
            "PurchaseOrderLine",
            "PurchaseOrderID"
        ),
        (
            "PurchaseOrder",
            "PurchaseOrderID",
            "GoodsReceipt",
            "PurchaseOrderID"
        ),
        (
            "GoodsReceipt",
            "GoodsReceiptID",
            "GoodsReceiptLine",
            "GoodsReceiptID"
        ),
        (
            "PurchaseOrderLine",
            "POLineID",
            "GoodsReceiptLine",
            "POLineID"
        ),
        (
            "Supplier",
            "SupplierID",
            "PurchaseInvoice",
            "SupplierID"
        ),
        (
            "PurchaseOrder",
            "PurchaseOrderID",
            "PurchaseInvoice",
            "PurchaseOrderID"
        ),
        (
            "PurchaseInvoice",
            "PurchaseInvoiceID",
            "PurchaseInvoiceLine",
            "PurchaseInvoiceID"
        ),
        (
            "PurchaseOrderLine",
            "POLineID",
            "PurchaseInvoiceLine",
            "POLineID"
        ),
        (
            "GoodsReceiptLine",
            "GoodsReceiptLineID",
            "PurchaseInvoiceLine",
            "GoodsReceiptLineID"
        ),
        (
            "PurchaseInvoice",
            "PurchaseInvoiceID",
            "DisbursementPayment",
            "PurchaseInvoiceID"
        ),
        (
            "Supplier",
            "SupplierID",
            "DisbursementPayment",
            "SupplierID"
        )
    }

    relationships = sorted(
        declared_relationships |
        analytical_relationships
    )

    relationship_report = []

    for parent, pk, child, fk in relationships:

        declared = (
            parent, pk, child, fk
        ) in declared_relationships

        parent_count = scalar(
            f"SELECT COUNT(*) FROM {qi(parent)}"
        )

        parent_distinct = scalar(
            f"""
            SELECT COUNT(DISTINCT {qi(pk)})
            FROM {qi(parent)}
            """
        )

        require(
            f"{parent}.{pk}: unique parent join key",
            parent_count == parent_distinct
        )

        result = query(
            f"""
            SELECT
                COUNT(*) AS ChildRecords,

                SUM(
                    CASE
                        WHEN c.{qi(fk)} IS NULL
                        THEN 1 ELSE 0
                    END
                ) AS NullRecords,

                SUM(
                    CASE
                        WHEN c.{qi(fk)} IS NOT NULL
                         AND p.{qi(pk)} IS NOT NULL
                        THEN 1 ELSE 0
                    END
                ) AS MatchedRecords,

                SUM(
                    CASE
                        WHEN c.{qi(fk)} IS NOT NULL
                         AND p.{qi(pk)} IS NULL
                        THEN 1 ELSE 0
                    END
                ) AS OrphanRecords

            FROM {qi(child)} c

            LEFT JOIN {qi(parent)} p
                ON c.{qi(fk)} = p.{qi(pk)}
            """
        )[0]

        actual_child_count = scalar(
            f"SELECT COUNT(*) FROM {qi(child)}"
        )

        require(
            f"{child}.{fk}: join preserves child grain",
            result["ChildRecords"] == actual_child_count
        )

        require(
            f"{child}.{fk}: relationship count identity",
            (
                result["NullRecords"]
                + result["MatchedRecords"]
                + result["OrphanRecords"]
            ) == actual_child_count
        )

        maximum_children = scalar(
            f"""
            SELECT COALESCE(MAX(ChildCount), 0)
            FROM (
                SELECT COUNT(*) AS ChildCount
                FROM {qi(child)}
                WHERE {qi(fk)} IS NOT NULL
                GROUP BY {qi(fk)}
            )
            """
        )

        if declared:

            require(
                f"{child}.{fk}: declared FK has no orphans",
                result["OrphanRecords"] == 0
            )

        else:

            review(
                "Undeclared relationship",
                f"{child}.{fk} -> {parent}.{pk}",
                (
                    f"Matched={result['MatchedRecords']}; "
                    f"Orphans={result['OrphanRecords']}"
                )
            )

        relationship_report.append({
            "Run_ID": RUN_ID,
            "Parent_Table": parent,
            "Parent_Key": pk,
            "Child_Table": child,
            "Foreign_Key": fk,
            "Declared_Foreign_Key": declared,
            "Child_Records": actual_child_count,
            "Matched_Records": result["MatchedRecords"],
            "Null_Records": result["NullRecords"],
            "Orphan_Records": result["OrphanRecords"],
            "Maximum_Children_Per_Parent": maximum_children,
            "Observed_Cardinality": (
                "One-to-many"
                if maximum_children > 1
                else "At most one-to-one"
            ),
            "Parent_Join_Grain_Preserved": True,
            "Technical_Join_Compatible": (
                result["OrphanRecords"] == 0
            ),
            "Business_Approved": False,
            "New_Foreign_Key_Authorised": False
        })

    save_report(
        "321_procurement_sql_relationship_assessment.csv",
        relationship_report
    )

    METRICS["Relationships_Assessed"] = len(
        relationship_report
    )

    METRICS["Declared_Relationships_Assessed"] = len(
        declared_relationships
    )

    METRICS["Undeclared_Relationships_Assessed"] = sum(
        not r["Declared_Foreign_Key"]
        for r in relationship_report
    )

    # --------------------------------------------------------
    # 3.5 Join fan-out simulations
    # --------------------------------------------------------

    section("JOIN FAN-OUT AND DOUBLE COUNTING ASSESSMENT")

    fanout_cases = [
        (
            "Order header to order lines",
            "PurchaseOrder",
            "PurchaseOrderID",
            [
                ("PurchaseOrderLine", "PurchaseOrderID")
            ],
            "OrderTotal"
        ),
        (
            "Order header to receipts and invoices",
            "PurchaseOrder",
            "PurchaseOrderID",
            [
                ("GoodsReceipt", "PurchaseOrderID"),
                ("PurchaseInvoice", "PurchaseOrderID")
            ],
            "OrderTotal"
        ),
        (
            "Order line to receipt and invoice lines",
            "PurchaseOrderLine",
            "POLineID",
            [
                ("GoodsReceiptLine", "POLineID"),
                ("PurchaseInvoiceLine", "POLineID")
            ],
            "LineTotal"
        ),
        (
            "Invoice header to lines and payments",
            "PurchaseInvoice",
            "PurchaseInvoiceID",
            [
                ("PurchaseInvoiceLine", "PurchaseInvoiceID"),
                ("DisbursementPayment", "PurchaseInvoiceID")
            ],
            "GrandTotal"
        ),
        (
            "Supplier to orders and invoices",
            "Supplier",
            "SupplierID",
            [
                ("PurchaseOrder", "SupplierID"),
                ("PurchaseInvoice", "SupplierID")
            ],
            None
        ),
        (
            "Supplier to orders, invoices and payments",
            "Supplier",
            "SupplierID",
            [
                ("PurchaseOrder", "SupplierID"),
                ("PurchaseInvoice", "SupplierID"),
                ("DisbursementPayment", "SupplierID")
            ],
            None
        )
    ]

    fanout_report = []

    for (
        name,
        parent,
        parent_key,
        children,
        amount_field
    ) in fanout_cases:

        parent_rows = query(
            f"""
            SELECT *
            FROM {qi(parent)}
            """
        )

        child_counts = []

        for child, child_key in children:

            counts = {
                row["JoinKey"]: row["ChildCount"]

                for row in query(
                    f"""
                    SELECT
                        {qi(child_key)} AS JoinKey,
                        COUNT(*) AS ChildCount
                    FROM {qi(child)}
                    WHERE {qi(child_key)} IS NOT NULL
                    GROUP BY {qi(child_key)}
                    """
                )
            }

            child_counts.append(counts)

        simulated_rows = 0
        duplicated_parents = 0
        original_minor = 0
        simulated_minor = 0
        maximum_multiplier = 0

        for row in parent_rows:

            key = row[parent_key]

            multiplier = 1

            for counts in child_counts:

                multiplier *= max(
                    counts.get(key, 0),
                    1
                )

            simulated_rows += multiplier

            maximum_multiplier = max(
                maximum_multiplier,
                multiplier
            )

            if multiplier > 1:
                duplicated_parents += 1

            if amount_field:

                value = minor(row[amount_field])

                original_minor += value

                simulated_minor += (
                    value * multiplier
                )

        fanout_report.append({
            "Run_ID": RUN_ID,
            "Simulation": name,
            "Parent_Table": parent,
            "Parent_Grain": parent_key,
            "Child_Tables": "|".join(
                table for table, key in children
            ),
            "Original_Parent_Records": len(parent_rows),
            "Simulated_Left_Join_Records": simulated_rows,
            "Additional_Records": (
                simulated_rows - len(parent_rows)
            ),
            "Duplicated_Parent_Records": duplicated_parents,
            "Maximum_Row_Multiplier": maximum_multiplier,
            "Monetary_Field": amount_field,
            "Original_Minor_Total": (
                original_minor
                if amount_field else None
            ),
            "Simulated_Minor_Total": (
                simulated_minor
                if amount_field else None
            ),
            "Monetary_Difference_Minor": (
                simulated_minor - original_minor
                if amount_field else None
            ),
            "Fanout_Risk": duplicated_parents > 0,
            "Required_Join_Strategy": (
                "Preaggregate child tables independently"
            )
        })

        require(
            f"{name}: simulated left join row identity",
            simulated_rows >= len(parent_rows)
        )

    save_report(
        "322_procurement_sql_fanout_assessment.csv",
        fanout_report
    )

    METRICS["Fanout_Simulations"] = len(
        fanout_report
    )

    METRICS["Fanout_Risk_Cases"] = sum(
        r["Fanout_Risk"]
        for r in fanout_report
    )

    # --------------------------------------------------------
    # 3.6 Independent SQL transaction reconciliation
    # --------------------------------------------------------

    section("INDEPENDENT SQL TRANSACTION RECONCILIATION")

    reconciliations = []

    order_amount = scalar(
        f"""
        SELECT SUM({sql_minor('OrderTotal')})
        FROM PurchaseOrder
        """
    )

    reconcile(
        reconciliations,
        "Recorded purchase commitments minor units",
        order_amount,
        minor(
            previous_metrics[
                "Recorded_Purchase_Commitments"
            ]
        )
    )

    order_count = scalar(
        "SELECT COUNT(*) FROM PurchaseOrder"
    )

    reconcile(
        reconciliations,
        "Purchase order count",
        order_count,
        previous_metrics["Purchase_Orders"]
    )

    reconcile(
        reconciliations,
        "Average purchase order value",
        (
            Decimal(order_amount) /
            HUNDRED /
            Decimal(order_count)
        ).quantize(
            CENT,
            rounding=ROUND_HALF_UP
        ),
        dec(
            previous_metrics[
                "Average_Purchase_Order_Value"
            ]
        )
    )

    order_mismatches = scalar(
        f"""
        WITH LineTotals AS (
            SELECT
                PurchaseOrderID,
                SUM(
                    {sql_minor('LineTotal')}
                ) AS LineTotalMinor
            FROM PurchaseOrderLine
            GROUP BY PurchaseOrderID
        )
        SELECT COUNT(*)
        FROM PurchaseOrder o
        LEFT JOIN LineTotals l
            ON o.PurchaseOrderID = l.PurchaseOrderID
        WHERE {sql_minor('o.OrderTotal')}
            != COALESCE(l.LineTotalMinor, 0)
        """
    )

    reconcile(
        reconciliations,
        "Purchase order header mismatches",
        order_mismatches,
        previous_metrics["Order_Header_Mismatches"]
    )

    for field, metric in [
        ("SubTotal", "Recorded_Invoice_Subtotal"),
        ("TaxAmount", "Recorded_Invoice_Tax"),
        ("GrandTotal", "Recorded_Invoice_Grand_Total")
    ]:

        actual = scalar(
            f"""
            SELECT SUM({sql_minor(qi(field))})
            FROM PurchaseInvoice
            """
        )

        reconcile(
            reconciliations,
            f"Purchase invoice {field} minor units",
            actual,
            minor(previous_metrics[metric])
        )

    invoice_subtotal_mismatches = scalar(
        f"""
        WITH LineTotals AS (
            SELECT
                PurchaseInvoiceID,
                SUM(
                    {sql_minor('LineTotal')}
                ) AS LineTotalMinor
            FROM PurchaseInvoiceLine
            GROUP BY PurchaseInvoiceID
        )
        SELECT COUNT(*)
        FROM PurchaseInvoice i
        LEFT JOIN LineTotals l
            ON i.PurchaseInvoiceID = l.PurchaseInvoiceID
        WHERE {sql_minor('i.SubTotal')}
            != COALESCE(l.LineTotalMinor, 0)
        """
    )

    reconcile(
        reconciliations,
        "Invoice subtotal mismatches",
        invoice_subtotal_mismatches,
        previous_metrics["Invoice_Subtotal_Mismatches"]
    )

    invoice_grand_total_mismatches = scalar(
        f"""
        SELECT COUNT(*)
        FROM PurchaseInvoice
        WHERE {sql_minor('GrandTotal')}
            != (
                {sql_minor('SubTotal')}
                + {sql_minor('TaxAmount')}
            )
        """
    )

    reconcile(
        reconciliations,
        "Invoice grand total mismatches",
        invoice_grand_total_mismatches,
        previous_metrics[
            "Invoice_Grand_Total_Mismatches"
        ]
    )

    converted_requisitions = scalar(
        """
        SELECT COUNT(DISTINCT r.RequisitionID)
        FROM PurchaseRequisition r
        INNER JOIN PurchaseOrderLine l
            ON r.RequisitionID = l.RequisitionID
        """
    )

    reconcile(
        reconciliations,
        "Converted requisitions",
        converted_requisitions,
        previous_metrics["Converted_Requisitions"]
    )

    cycle_result = query(
        """
        WITH FirstOrders AS (
            SELECT
                l.RequisitionID,
                MIN(o.OrderDate) AS FirstOrderDate
            FROM PurchaseOrderLine l
            INNER JOIN PurchaseOrder o
                ON l.PurchaseOrderID = o.PurchaseOrderID
            GROUP BY l.RequisitionID
        )
        SELECT
            COUNT(*) AS EligibleRequisitions,
            SUM(
                CAST(
                    julianday(f.FirstOrderDate)
                    - julianday(r.RequestDate)
                    AS INTEGER
                )
            ) AS TotalCycleDays
        FROM PurchaseRequisition r
        INNER JOIN FirstOrders f
            ON r.RequisitionID = f.RequisitionID
        WHERE f.FirstOrderDate >= r.RequestDate
        """
    )[0]

    cycle_average = (
        Decimal(cycle_result["TotalCycleDays"]) /
        Decimal(cycle_result["EligibleRequisitions"])
    ).quantize(Decimal("0.000001"))

    reconcile(
        reconciliations,
        "Average procurement cycle days",
        cycle_average,
        dec(
            previous_metrics[
                "Average_Procurement_Cycle_Days"
            ]
        )
    )

    # --------------------------------------------------------
    # 3.7 Receipt fulfilment and delivery SQL assessment
    # --------------------------------------------------------

    section("RECEIPT AND DELIVERY SQL ASSESSMENT")

    # REAL quantities are diagnostic here.
    # Exact Decimal quantity comparison follows below.

    receipt_cte = """
    WITH EligibleReceipts AS (
        SELECT
            rl.GoodsReceiptLineID,
            rl.POLineID,
            r.ReceiptDate,
            CAST(rl.QuantityReceived AS REAL)
                AS ReceivedQuantity

        FROM GoodsReceiptLine rl

        INNER JOIN GoodsReceipt r
            ON rl.GoodsReceiptID = r.GoodsReceiptID

        INNER JOIN PurchaseOrderLine l
            ON rl.POLineID = l.POLineID

        INNER JOIN PurchaseOrder o
            ON l.PurchaseOrderID = o.PurchaseOrderID

        WHERE rl.ItemID = l.ItemID
          AND r.PurchaseOrderID = l.PurchaseOrderID
          AND r.ReceiptDate >= o.OrderDate
    ),

    RunningReceipts AS (
        SELECT
            *,
            SUM(ReceivedQuantity) OVER (
                PARTITION BY POLineID
                ORDER BY ReceiptDate, GoodsReceiptLineID
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS CumulativeReceived
        FROM EligibleReceipts
    ),

    ReceiptTotals AS (
        SELECT
            POLineID,
            SUM(ReceivedQuantity) AS ReceivedQuantity,
            COUNT(*) AS EligibleReceiptLines
        FROM EligibleReceipts
        GROUP BY POLineID
    ),

    CompletionDates AS (
        SELECT
            rr.POLineID,
            MIN(rr.ReceiptDate) AS CompletionDate
        FROM RunningReceipts rr
        INNER JOIN PurchaseOrderLine l
            ON rr.POLineID = l.POLineID
        WHERE rr.CumulativeReceived
            >= CAST(l.Quantity AS REAL) - 0.00000001
        GROUP BY rr.POLineID
    ),

    LineResults AS (
        SELECT
            l.POLineID,
            l.PurchaseOrderID,
            l.ItemID,
            CAST(l.Quantity AS REAL) AS OrderedQuantity,
            COALESCE(rt.ReceivedQuantity, 0)
                AS ReceivedQuantity,
            COALESCE(rt.EligibleReceiptLines, 0)
                AS EligibleReceiptLines,
            cd.CompletionDate,

            CASE
                WHEN COALESCE(rt.ReceivedQuantity, 0) = 0
                    THEN 'No observed eligible receipt'

                WHEN COALESCE(rt.ReceivedQuantity, 0)
                    < CAST(l.Quantity AS REAL) - 0.00000001
                    THEN 'Partially received'

                WHEN COALESCE(rt.ReceivedQuantity, 0)
                    > CAST(l.Quantity AS REAL) + 0.00000001
                    THEN 'Overreceived'

                ELSE 'Fully received'
            END AS FulfilmentClassification

        FROM PurchaseOrderLine l

        LEFT JOIN ReceiptTotals rt
            ON l.POLineID = rt.POLineID

        LEFT JOIN CompletionDates cd
            ON l.POLineID = cd.POLineID
    )
    """

    receipt_results = query(
        receipt_cte +
        """
        SELECT *
        FROM LineResults
        ORDER BY POLineID
        """
    )

    require(
        "Receipt SQL preserves order line grain",
        len(receipt_results) == 24842
    )

    previous_receipts = {
        row["POLineID"]: row

        for row in read_csv(
            VALIDATION /
            "298_procurement_receipt_fulfilment.csv"
        )
    }

    require(
        "Previous receipt evidence has unique line grain",
        len(previous_receipts) == 24842
    )

    receipt_report = []

    receipt_mismatches = 0

    for row in receipt_results:

        expected = previous_receipts[
            row["POLineID"]
        ]

        quantity_difference = abs(
            dec(row["ReceivedQuantity"])
            - dec(expected["EligibleReceivedQuantity"])
        )

        classification_match = (
            row["FulfilmentClassification"]
            == expected["FulfilmentClassification"]
        )

        completion_match = (
            str(row["CompletionDate"] or "")
            == expected["CompletionDate"]
        )

        quantity_match = (
            quantity_difference
            <= Decimal("0.00000001")
        )

        eligible_count_match = (
            row["EligibleReceiptLines"]
            == int(expected["EligibleReceiptLines"])
        )

        passed = all([
            quantity_match,
            classification_match,
            completion_match,
            eligible_count_match
        ])

        receipt_mismatches += int(not passed)

        receipt_report.append({
            "Run_ID": RUN_ID,
            "POLineID": row["POLineID"],
            "PurchaseOrderID": row["PurchaseOrderID"],
            "ItemID": row["ItemID"],
            "SQL_Received_Quantity": row["ReceivedQuantity"],
            "Previous_Received_Quantity": (
                expected["EligibleReceivedQuantity"]
            ),
            "Absolute_Quantity_Difference": (
                quantity_difference
            ),
            "Quantity_Within_Tolerance": quantity_match,
            "Eligible_Receipt_Count_Match": (
                eligible_count_match
            ),
            "Classification_Match": classification_match,
            "Completion_Date_Match": completion_match,
            "Status": "PASS" if passed else "FAIL"
        })

    require(
        "Receipt line SQL results reconcile",
        receipt_mismatches == 0,
        receipt_mismatches
    )

    save_report(
        "323_procurement_sql_receipt_reconciliation.csv",
        receipt_report
    )

    actual_fulfilment = Counter(
        row["FulfilmentClassification"]
        for row in receipt_results
    )

    for classification, expected_count in (
        previous_metrics[
            "Receipt_Fulfilment_Classification"
        ].items()
    ):

        reconcile(
            reconciliations,
            f"Fulfilment: {classification}",
            actual_fulfilment[classification],
            expected_count
        )

    delivery_results = query(
        receipt_cte +
        """
        , OrderCompletion AS (
            SELECT
                PurchaseOrderID,
                COUNT(*) AS OrderLines,
                COUNT(CompletionDate) AS CompletedLines,
                MAX(CompletionDate) AS CompletionDate
            FROM LineResults
            GROUP BY PurchaseOrderID
        )

        SELECT
            o.PurchaseOrderID,
            o.SupplierID,
            o.ExpectedDeliveryDate,

            CASE
                WHEN c.OrderLines > 0
                 AND c.OrderLines = c.CompletedLines
                    THEN c.CompletionDate
                ELSE NULL
            END AS CompletionDate,

            CASE
                WHEN c.OrderLines > 0
                 AND c.OrderLines = c.CompletedLines
                    THEN 1
                ELSE 0
            END AS Completed,

            CASE
                WHEN c.OrderLines > 0
                 AND c.OrderLines = c.CompletedLines
                 AND c.CompletionDate
                    <= o.ExpectedDeliveryDate
                    THEN 1
                ELSE 0
            END AS OnTime

        FROM PurchaseOrder o

        LEFT JOIN OrderCompletion c
            ON o.PurchaseOrderID = c.PurchaseOrderID
        """
    )

    require(
        "Delivery SQL preserves purchase order grain",
        len(delivery_results) == 18832
    )

    completed_orders = sum(
        row["Completed"]
        for row in delivery_results
    )

    on_time_orders = sum(
        row["OnTime"]
        for row in delivery_results
    )

    reconcile(
        reconciliations,
        "Completed purchase orders",
        completed_orders,
        previous_metrics["Completed_Purchase_Orders"]
    )

    reconcile(
        reconciliations,
        "On-time completed purchase orders",
        on_time_orders,
        previous_metrics["On_Time_Completed_Orders"]
    )

    reconcile(
        reconciliations,
        "On-time delivery percentage",
        pct(on_time_orders, completed_orders),
        dec(
            previous_metrics[
                "Diagnostic_On_Time_Delivery_Pct"
            ]
        )
    )

    previous_delivery = {
        row["PurchaseOrderID"]: row

        for row in read_csv(
            VALIDATION /
            "300_procurement_delivery_performance.csv"
        )
    }

    require(
        "Previous delivery evidence covers all orders",
        len(previous_delivery) == 18832
    )

    delivery_report = []

    for row in delivery_results:

        expected = previous_delivery[
            row["PurchaseOrderID"]
        ]

        completed_match = (
            bool(row["Completed"])
            == (
                expected["AllLinesCompleted"].lower()
                == "true"
            )
        )

        completion_match = (
            str(row["CompletionDate"] or "")
            == expected["CompletionDate"]
        )

        expected_on_time = (
            expected["OnTimeDelivery"].lower()
            == "true"
        )

        on_time_match = (
            bool(row["OnTime"]) == expected_on_time
        )

        passed = all([
            completed_match,
            completion_match,
            on_time_match
        ])

        delivery_report.append({
            "Run_ID": RUN_ID,
            **row,
            "Completed_Match": completed_match,
            "Completion_Date_Match": completion_match,
            "On_Time_Match": on_time_match,
            "Status": "PASS" if passed else "FAIL"
        })

    require(
        "All delivery records independently reconcile",
        all(
            row["Status"] == "PASS"
            for row in delivery_report
        )
    )

    save_report(
        "324_procurement_sql_delivery_reconciliation.csv",
        delivery_report
    )

    # --------------------------------------------------------
    # 3.8 Three-way matching and purchase price variance
    # --------------------------------------------------------

    section("THREE-WAY MATCHING SQL ASSESSMENT")

    matching_rows = query(
        """
        SELECT
            il.PILineID,
            il.PurchaseInvoiceID,
            il.POLineID,
            il.GoodsReceiptLineID,
            il.Quantity,
            il.UnitCost AS InvoiceUnitCost,
            pl.UnitCost AS OrderUnitCost,

            CASE
                WHEN pl.POLineID IS NOT NULL
                 AND pl.ItemID = il.ItemID
                 AND po.SupplierID = i.SupplierID
                 AND i.PurchaseOrderID
                    = po.PurchaseOrderID
                    THEN 1
                ELSE 0
            END AS ComparablePrice,

            CASE
                WHEN pl.POLineID IS NOT NULL
                 AND rl.GoodsReceiptLineID IS NOT NULL
                 AND pl.ItemID = il.ItemID
                 AND rl.ItemID = il.ItemID
                 AND po.SupplierID = i.SupplierID
                 AND i.PurchaseOrderID
                    = po.PurchaseOrderID
                 AND rl.POLineID = pl.POLineID
                 AND r.PurchaseOrderID
                    = po.PurchaseOrderID
                    THEN 1
                ELSE 0
            END AS StructuralMatch,

            CASE
                WHEN il.POLineID IS NULL
                 AND il.GoodsReceiptLineID IS NULL
                    THEN 1
                ELSE 0
            END AS NonPOLine,

            CASE
                WHEN il.GoodsReceiptLineID IS NOT NULL
                 AND rl.GoodsReceiptLineID IS NULL
                    THEN 1
                ELSE 0
            END AS ReceiptLinkOrphan

        FROM PurchaseInvoiceLine il

        INNER JOIN PurchaseInvoice i
            ON il.PurchaseInvoiceID = i.PurchaseInvoiceID

        LEFT JOIN PurchaseOrderLine pl
            ON il.POLineID = pl.POLineID

        LEFT JOIN PurchaseOrder po
            ON pl.PurchaseOrderID = po.PurchaseOrderID

        LEFT JOIN GoodsReceiptLine rl
            ON il.GoodsReceiptLineID
                = rl.GoodsReceiptLineID

        LEFT JOIN GoodsReceipt r
            ON rl.GoodsReceiptID = r.GoodsReceiptID
        """
    )

    require(
        "Three-way matching preserves invoice line grain",
        len(matching_rows) == 40648
    )

    previous_matching = {
        row["PILineID"]: row

        for row in read_csv(
            VALIDATION /
            "302_procurement_three_way_matching.csv"
        )
    }

    require(
        "Previous matching evidence has complete line grain",
        len(previous_matching) == 40648
    )

    matching_report = []
    price_variance_total = ZERO
    matching_counts = Counter()

    for row in matching_rows:

        expected = previous_matching[
            row["PILineID"]
        ]

        if row["NonPOLine"]:

            classification = "Non-PO invoice line"

        elif row["StructuralMatch"]:

            classification = "Structurally matched"

        else:

            classification = "Linkage review required"

        matching_counts[classification] += 1

        variance = None

        if row["ComparablePrice"]:

            variance = (
                (
                    dec(row["InvoiceUnitCost"])
                    - dec(row["OrderUnitCost"])
                )
                * dec(row["Quantity"])
            ).quantize(
                CENT,
                rounding=ROUND_HALF_UP
            )

            price_variance_total += variance

        expected_variance = (
            None
            if missing(
                expected["DiagnosticPriceVariance"]
            )
            else dec(
                expected["DiagnosticPriceVariance"]
            )
        )

        classification_match = (
            classification
            == expected["Classification"]
        )

        variance_match = (
            variance == expected_variance
        )

        comparable_match = (
            bool(row["ComparablePrice"])
            == (
                expected["ComparablePrice"].lower()
                == "true"
            )
        )

        passed = all([
            classification_match,
            variance_match,
            comparable_match
        ])

        matching_report.append({
            "Run_ID": RUN_ID,
            "PILineID": row["PILineID"],
            "PurchaseInvoiceID": row["PurchaseInvoiceID"],
            "POLineID": row["POLineID"],
            "GoodsReceiptLineID": row["GoodsReceiptLineID"],
            "Classification": classification,
            "ComparablePrice": bool(row["ComparablePrice"]),
            "DiagnosticPriceVariance": variance,
            "Classification_Match": classification_match,
            "Comparable_Price_Match": comparable_match,
            "Price_Variance_Match": variance_match,
            "Status": "PASS" if passed else "FAIL"
        })

    require(
        "All three-way matching records reconcile",
        all(
            row["Status"] == "PASS"
            for row in matching_report
        )
    )

    reconcile(
        reconciliations,
        "Comparable invoice lines",
        sum(
            row["ComparablePrice"]
            for row in matching_rows
        ),
        previous_metrics[
            "Price_Comparable_Invoice_Lines"
        ]
    )

    reconcile(
        reconciliations,
        "Diagnostic purchase price variance",
        price_variance_total,
        dec(
            previous_metrics[
                "Diagnostic_Purchase_Price_Variance"
            ]
        )
    )

    reconcile(
        reconciliations,
        "Undeclared receipt link orphans",
        sum(
            row["ReceiptLinkOrphan"]
            for row in matching_rows
        ),
        previous_metrics[
            "Undeclared_Receipt_Link_Orphans"
        ]
    )

    for classification, expected_count in (
        previous_metrics[
            "Three_Way_Matching_Classification"
        ].items()
    ):

        reconcile(
            reconciliations,
            f"Matching: {classification}",
            matching_counts[classification],
            expected_count
        )

    save_report(
        "325_procurement_sql_matching_reconciliation.csv",
        matching_report
    )

    # --------------------------------------------------------
    # 3.9 Payment allocation and invoice balances
    # --------------------------------------------------------

    section("PAYMENT AND INVOICE BALANCE SQL ASSESSMENT")

    cutoff = str(
        previous_metrics["Reporting_Cutoff"]
    )

    independent_cutoff = scalar(
        """
        SELECT MAX(TransactionDate)
        FROM (
            SELECT MAX(InvoiceDate) AS TransactionDate
            FROM PurchaseInvoice

            UNION ALL

            SELECT MAX(PaymentDate)
            FROM DisbursementPayment
        )
        """
    )

    require(
        "Reporting cutoff independently reconciles",
        independent_cutoff == cutoff,
        independent_cutoff
    )

    payment_total = scalar(
        f"""
        SELECT SUM({sql_minor('Amount')})
        FROM DisbursementPayment
        """
    )

    reconcile(
        reconciliations,
        "Recorded payments minor units",
        payment_total,
        minor(
            previous_metrics[
                "Recorded_Disbursement_Payments"
            ]
        )
    )

    balance_sql = f"""
    WITH EligiblePayments AS (
        SELECT
            p.DisbursementID,
            p.PurchaseInvoiceID,
            p.PaymentDate,
            {sql_minor('p.Amount')} AS AmountMinor

        FROM DisbursementPayment p

        INNER JOIN PurchaseInvoice i
            ON p.PurchaseInvoiceID = i.PurchaseInvoiceID

        WHERE p.SupplierID = i.SupplierID
          AND p.PaymentDate >= i.InvoiceDate
          AND p.PaymentDate <= ?
    ),

    PaymentTotals AS (
        SELECT
            PurchaseInvoiceID,
            COUNT(*) AS PaymentCount,
            SUM(AmountMinor) AS AllocatedMinor
        FROM EligiblePayments
        GROUP BY PurchaseInvoiceID
    ),

    RunningPayments AS (
        SELECT
            *,
            SUM(AmountMinor) OVER (
                PARTITION BY PurchaseInvoiceID
                ORDER BY PaymentDate, DisbursementID
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS CumulativeMinor
        FROM EligiblePayments
    ),

    SettlementDates AS (
        SELECT
            p.PurchaseInvoiceID,
            MIN(p.PaymentDate) AS SettlementDate

        FROM RunningPayments p

        INNER JOIN PurchaseInvoice i
            ON p.PurchaseInvoiceID = i.PurchaseInvoiceID

        WHERE p.CumulativeMinor
            >= {sql_minor('i.GrandTotal')}

        GROUP BY p.PurchaseInvoiceID
    ),

    InvoiceBalances AS (
        SELECT
            i.PurchaseInvoiceID,
            i.SupplierID,
            i.InvoiceDate,
            i.DueDate,
            i.Status AS RecordedStatus,

            {sql_minor('i.GrandTotal')}
                AS InvoiceMinor,

            COALESCE(p.PaymentCount, 0)
                AS PaymentCount,

            COALESCE(p.AllocatedMinor, 0)
                AS AllocatedMinor,

            {sql_minor('i.GrandTotal')}
                - COALESCE(p.AllocatedMinor, 0)
                AS SignedBalanceMinor,

            MAX(
                {sql_minor('i.GrandTotal')}
                - COALESCE(p.AllocatedMinor, 0),
                0
            ) AS OutstandingMinor,

            MAX(
                COALESCE(p.AllocatedMinor, 0)
                - {sql_minor('i.GrandTotal')},
                0
            ) AS OverpaymentMinor,

            s.SettlementDate

        FROM PurchaseInvoice i

        LEFT JOIN PaymentTotals p
            ON i.PurchaseInvoiceID = p.PurchaseInvoiceID

        LEFT JOIN SettlementDates s
            ON i.PurchaseInvoiceID = s.PurchaseInvoiceID

        WHERE i.InvoiceDate <= ?
    )

    SELECT
        *,

        CASE
            WHEN OutstandingMinor > 0
                THEN MAX(
                    CAST(
                        julianday(?) - julianday(DueDate)
                        AS INTEGER
                    ),
                    0
                )
            ELSE 0
        END AS OverdueDays,

        CASE
            WHEN SettlementDate IS NOT NULL
             AND SettlementDate <= DueDate
                THEN 1
            ELSE 0
        END AS OnTimeSettlement

    FROM InvoiceBalances
    """

    balance_rows = query(
        balance_sql,
        (cutoff, cutoff, cutoff)
    )

    require(
        "Invoice balance SQL preserves invoice grain",
        len(balance_rows) == 40204
    )

    previous_balances = {
        row["PurchaseInvoiceID"]: row

        for row in read_csv(
            VALIDATION /
            "304_procurement_invoice_balance.csv"
        )
    }

    require(
        "Previous balance evidence has complete invoice grain",
        len(previous_balances) == 40204
    )

    balance_report = []

    for row in balance_rows:

        expected = previous_balances[
            row["PurchaseInvoiceID"]
        ]

        amount_match = (
            row["InvoiceMinor"]
            == minor(expected["InvoiceAmount"])
        )

        allocation_match = (
            row["AllocatedMinor"]
            == minor(
                expected["AllocatedPaymentAmount"]
            )
        )

        balance_match = (
            row["OutstandingMinor"]
            == minor(expected["OutstandingBalance"])
        )

        excess_match = (
            row["OverpaymentMinor"]
            == minor(expected["ExcessPayment"])
        )

        signed_match = (
            row["SignedBalanceMinor"]
            == minor(expected["SignedBalance"])
        )

        payment_count_match = (
            row["PaymentCount"]
            == int(expected["EligiblePaymentCount"])
        )

        settlement_match = (
            str(row["SettlementDate"] or "")
            == expected["SettlementDate"]
        )

        overdue_match = (
            row["OverdueDays"]
            == int(expected["OverdueDays"])
        )

        on_time_match = (
            bool(row["OnTimeSettlement"])
            == (
                expected["OnTimeSettlement"].lower()
                == "true"
            )
        )

        passed = all([
            amount_match,
            allocation_match,
            balance_match,
            excess_match,
            signed_match,
            payment_count_match,
            settlement_match,
            overdue_match,
            on_time_match
        ])

        balance_report.append({
            "Run_ID": RUN_ID,
            **row,
            "ReportingCutoff": cutoff,
            "Invoice_Amount_Match": amount_match,
            "Allocation_Match": allocation_match,
            "Outstanding_Balance_Match": balance_match,
            "Overpayment_Match": excess_match,
            "Signed_Balance_Match": signed_match,
            "Payment_Count_Match": payment_count_match,
            "Settlement_Date_Match": settlement_match,
            "Overdue_Days_Match": overdue_match,
            "On_Time_Settlement_Match": on_time_match,
            "Status": "PASS" if passed else "FAIL"
        })

    require(
        "All invoice balance records independently reconcile",
        all(
            row["Status"] == "PASS"
            for row in balance_report
        )
    )

    allocated_total = sum(
        row["AllocatedMinor"]
        for row in balance_rows
    )

    outstanding_total = sum(
        row["OutstandingMinor"]
        for row in balance_rows
    )

    overpayment_total = sum(
        row["OverpaymentMinor"]
        for row in balance_rows
    )

    overdue_total = sum(
        row["OutstandingMinor"]
        for row in balance_rows
        if row["OverdueDays"] > 0
    )

    settled = sum(
        row["SettlementDate"] is not None
        for row in balance_rows
    )

    on_time_settled = sum(
        row["OnTimeSettlement"]
        for row in balance_rows
    )

    for name, actual, metric in [
        (
            "Eligible allocated payments",
            allocated_total,
            "Eligible_Allocated_Payments"
        ),
        (
            "Outstanding invoice balance",
            outstanding_total,
            "Diagnostic_Outstanding_Balance"
        ),
        (
            "Overpayment balance",
            overpayment_total,
            "Diagnostic_Overpayment_Balance"
        ),
        (
            "Overdue invoice balance",
            overdue_total,
            "Overdue_Invoice_Balance"
        )
    ]:

        reconcile(
            reconciliations,
            name + " minor units",
            actual,
            minor(previous_metrics[metric])
        )

    reconcile(
        reconciliations,
        "Fully settled invoices",
        settled,
        previous_metrics["Fully_Settled_Invoices"]
    )

    reconcile(
        reconciliations,
        "On-time settled invoices",
        on_time_settled,
        previous_metrics["On_Time_Settled_Invoices"]
    )

    reconcile(
        reconciliations,
        "On-time settlement percentage",
        pct(on_time_settled, settled),
        dec(
            previous_metrics[
                "Diagnostic_On_Time_Settlement_Pct"
            ]
        )
    )

    require(
        "Invoice balance identity",
        sum(
            row["InvoiceMinor"]
            for row in balance_rows
        ) - allocated_total
        == outstanding_total - overpayment_total
    )

    save_report(
        "326_procurement_sql_balance_reconciliation.csv",
        balance_report
    )

    # --------------------------------------------------------
    # 3.10 Supplier aggregation
    # --------------------------------------------------------

    section("SUPPLIER AGGREGATION ASSESSMENT")

    supplier_results = query(
        f"""
        WITH Orders AS (
            SELECT
                SupplierID,
                COUNT(*) AS OrderCount,
                SUM(
                    {sql_minor('OrderTotal')}
                ) AS CommitmentsMinor
            FROM PurchaseOrder
            GROUP BY SupplierID
        ),

        Invoices AS (
            SELECT
                SupplierID,
                COUNT(*) AS InvoiceCount,
                SUM(
                    {sql_minor('GrandTotal')}
                ) AS InvoiceMinor
            FROM PurchaseInvoice
            GROUP BY SupplierID
        ),

        Payments AS (
            SELECT
                SupplierID,
                COUNT(*) AS PaymentCount,
                SUM(
                    {sql_minor('Amount')}
                ) AS PaymentMinor
            FROM DisbursementPayment
            GROUP BY SupplierID
        )

        SELECT
            s.SupplierID,
            s.SupplierName,
            s.IsApproved,
            COALESCE(o.OrderCount, 0) AS OrderCount,
            COALESCE(o.CommitmentsMinor, 0)
                AS CommitmentsMinor,
            COALESCE(i.InvoiceCount, 0) AS InvoiceCount,
            COALESCE(i.InvoiceMinor, 0) AS InvoiceMinor,
            COALESCE(p.PaymentCount, 0) AS PaymentCount,
            COALESCE(p.PaymentMinor, 0) AS PaymentMinor

        FROM Supplier s

        LEFT JOIN Orders o
            ON s.SupplierID = o.SupplierID

        LEFT JOIN Invoices i
            ON s.SupplierID = i.SupplierID

        LEFT JOIN Payments p
            ON s.SupplierID = p.SupplierID

        ORDER BY CommitmentsMinor DESC, s.SupplierID
        """
    )

    require(
        "Supplier SQL preserves supplier grain",
        len(supplier_results) == 110
    )

    previous_suppliers = {
        row["SupplierID"]: row

        for row in read_csv(
            VALIDATION /
            "306_procurement_supplier_performance.csv"
        )
    }

    require(
        "Previous supplier evidence covers all suppliers",
        len(previous_suppliers) == 110
    )

    supplier_report = []

    for row in supplier_results:

        expected = previous_suppliers[
            row["SupplierID"]
        ]

        order_count_match = (
            row["OrderCount"]
            == int(expected["PurchaseOrderCount"])
        )

        commitment_match = (
            row["CommitmentsMinor"]
            == minor(expected["RecordedCommitments"])
        )

        invoice_match = (
            row["InvoiceMinor"]
            == minor(expected["RecordedInvoiceValue"])
        )

        payment_match = (
            row["PaymentMinor"]
            == minor(expected["RecordedPaymentValue"])
        )

        passed = all([
            order_count_match,
            commitment_match,
            invoice_match,
            payment_match
        ])

        supplier_report.append({
            "Run_ID": RUN_ID,
            **row,
            "Order_Count_Match": order_count_match,
            "Commitment_Match": commitment_match,
            "Invoice_Value_Match": invoice_match,
            "Payment_Value_Match": payment_match,
            "Status": "PASS" if passed else "FAIL"
        })

    require(
        "All supplier aggregation records reconcile",
        all(
            row["Status"] == "PASS"
            for row in supplier_report
        )
    )

    top_five_minor = sum(
        row["CommitmentsMinor"]
        for row in supplier_results[:5]
    )

    reconcile(
        reconciliations,
        "Top five supplier concentration percentage",
        pct(top_five_minor, order_amount),
        dec(
            previous_metrics[
                "Top_5_Supplier_Concentration_Pct"
            ]
        )
    )

    reconcile(
        reconciliations,
        "Approved suppliers",
        sum(
            int(row["IsApproved"]) == 1
            for row in supplier_results
        ),
        previous_metrics["Approved_Suppliers"]
    )

    reconcile(
        reconciliations,
        "Orders from currently unapproved suppliers",
        sum(
            row["OrderCount"]
            for row in supplier_results
            if int(row["IsApproved"]) != 1
        ),
        previous_metrics[
            "Unapproved_Supplier_Order_Count"
        ]
    )

    save_report(
        "327_procurement_sql_supplier_reconciliation.csv",
        supplier_report
    )

    # --------------------------------------------------------
    # 3.11 Monthly reporting assessment
    # --------------------------------------------------------

    section("MONTHLY PROCUREMENT REPORTING ASSESSMENT")

    monthly_report = []

    monthly_specifications = [
        (
            "PurchaseOrder",
            "OrderDate",
            "OrderTotal",
            "PurchaseOrderCount",
            "RecordedCommitments"
        ),
        (
            "PurchaseInvoice",
            "InvoiceDate",
            "GrandTotal",
            "InvoiceCount",
            "RecordedInvoiceValue"
        ),
        (
            "DisbursementPayment",
            "PaymentDate",
            "Amount",
            "PaymentCount",
            "RecordedPaymentValue"
        )
    ]

    previous_monthly = {
        row["ReportingPeriod"]: row

        for row in read_csv(
            VALIDATION /
            "307_procurement_monthly_activity.csv"
        )
    }

    for (
        table,
        date_field,
        amount_field,
        count_name,
        amount_name
    ) in monthly_specifications:

        rows = query(
            f"""
            SELECT
                substr({qi(date_field)}, 1, 7)
                    AS ReportingPeriod,
                COUNT(*) AS TransactionCount,
                SUM(
                    {sql_minor(qi(amount_field))}
                ) AS AmountMinor

            FROM {qi(table)}

            GROUP BY substr({qi(date_field)}, 1, 7)

            ORDER BY ReportingPeriod
            """
        )

        observed_periods = {
            row["ReportingPeriod"]
            for row in rows
        }

        expected_periods = {
            period
            for period, row in previous_monthly.items()
            if int(row[count_name]) > 0
        }

        require(
            f"{table}: monthly period coverage",
            observed_periods == expected_periods
        )

        for row in rows:

            expected = previous_monthly[
                row["ReportingPeriod"]
            ]

            count_match = (
                row["TransactionCount"]
                == int(expected[count_name])
            )

            amount_match = (
                row["AmountMinor"]
                == minor(expected[amount_name])
            )

            monthly_report.append({
                "Run_ID": RUN_ID,
                "Source_Table": table,
                "Date_Field": date_field,
                **row,
                "Count_Match": count_match,
                "Amount_Match": amount_match,
                "Status": (
                    "PASS"
                    if count_match and amount_match
                    else "FAIL"
                )
            })

    require(
        "All monthly reporting results reconcile",
        all(
            row["Status"] == "PASS"
            for row in monthly_report
        )
    )

    save_report(
        "328_procurement_sql_monthly_reconciliation.csv",
        monthly_report
    )

    # --------------------------------------------------------
    # 3.12 Procurement-to-ledger integration
    # --------------------------------------------------------

    section("PROCUREMENT FINANCIAL INTEGRATION")

    ledger_report = []

    ledger_source_types = query(
        """
        SELECT DISTINCT SourceDocumentType
        FROM GLEntry
        WHERE SourceDocumentType IS NOT NULL
        ORDER BY SourceDocumentType
        """
    )

    ledger_sources = {
        row["SourceDocumentType"]
        for row in ledger_source_types
    }

    ledger_document_sets = defaultdict(set)

    for row in connection.execute(
        """
        SELECT DISTINCT
            SourceDocumentType,
            SourceDocumentID
        FROM GLEntry
        WHERE SourceDocumentID IS NOT NULL
          AND SourceDocumentType IS NOT NULL
        """
    ):

        ledger_document_sets[
            row["SourceDocumentType"]
        ].add(
            row["SourceDocumentID"]
        )

    for table in [
        "PurchaseOrder",
        "GoodsReceipt",
        "PurchaseInvoice",
        "DisbursementPayment"
    ]:

        primary_key = EXPECTED_TABLES[table][2]

        source_ids = {
            row["DocumentID"]

            for row in query(
                f"""
                SELECT {qi(primary_key)} AS DocumentID
                FROM {qi(table)}
                """
            )
        }

        for source_type in sorted(ledger_sources):

            ledger_ids = ledger_document_sets[
                source_type
            ]

            matched_ids = source_ids & ledger_ids

            ledger_report.append({
                "Run_ID": RUN_ID,
                "Procurement_Table": table,
                "Ledger_Source_Document_Type": source_type,
                "Procurement_Documents": len(source_ids),
                "Ledger_Documents": len(ledger_ids),
                "Identifier_Matches": len(matched_ids),
                "Unmatched_Procurement_Documents": (
                    len(source_ids) - len(matched_ids)
                ),
                "Diagnostic_Coverage_Pct": pct(
                    len(matched_ids),
                    len(source_ids)
                ),
                "Exact_Type_Name_Match": (
                    source_type == table
                ),
                "Semantic_Mapping_Approved": False,
                "Financial_Reconciliation_Approved": False
            })

    save_report(
        "329_procurement_sql_ledger_linkage.csv",
        ledger_report
    )

    # Candidate source/account profiling.
    # Identifier overlap alone does not prove an accounting link.

    candidate_source_types = {
        row["Ledger_Source_Document_Type"]
        for row in ledger_report
        if row["Identifier_Matches"] > 0
    }

    account_report = []

    for source_type in sorted(candidate_source_types):

        rows = query(
            f"""
            SELECT
                SourceDocumentType,
                AccountID,
                COUNT(*) AS LedgerRecords,
                COUNT(DISTINCT SourceDocumentID)
                    AS DistinctDocuments,

                COALESCE(
                    SUM({sql_minor('Debit')}),
                    0
                ) AS DebitMinor,

                COALESCE(
                    SUM({sql_minor('Credit')}),
                    0
                ) AS CreditMinor

            FROM GLEntry

            WHERE SourceDocumentType = ?

            GROUP BY SourceDocumentType, AccountID
            """,
            (source_type,)
        )

        for row in rows:

            account_report.append({
                "Run_ID": RUN_ID,
                **row,
                "NetDebitMinor": (
                    row["DebitMinor"]
                    - row["CreditMinor"]
                ),
                "Account_Mapping_Approved": False
            })

    save_report(
        "330_procurement_sql_ledger_account_profile.csv",
        account_report
    )

    review(
        "Financial integration",
        "Procurement-to-ledger account mappings remain provisional",
        (
            f"Candidate source types: "
            f"{len(candidate_source_types)}"
        )
    )

    # --------------------------------------------------------
    # 3.13 Analytical view architecture
    # --------------------------------------------------------

    section("PROCUREMENT ANALYTICAL VIEW SPECIFICATIONS")

    specifications = [
        (
            "vw_prc_supplier",
            "SupplierID",
            "Supplier",
            110,
            "One record per supplier",
            "Exclude banking and personal contact fields"
        ),
        (
            "vw_prc_requisition",
            "RequisitionID",
            "PurchaseRequisition",
            25364,
            "One record per requisition",
            "Preserve source status and exact monetary values"
        ),
        (
            "vw_prc_requisition_conversion",
            "RequisitionID",
            "vw_prc_requisition|PurchaseOrderLine|PurchaseOrder",
            25364,
            "One record per requisition",
            "Preaggregate linked orders and first order date"
        ),
        (
            "vw_prc_order_header",
            "PurchaseOrderID",
            "PurchaseOrder|vw_prc_supplier",
            18832,
            "One record per purchase order",
            "Supplier join must preserve order grain"
        ),
        (
            "vw_prc_order_line",
            "POLineID",
            "PurchaseOrderLine|vw_prc_order_header",
            24842,
            "One record per purchase order line",
            "Preserve recorded line totals"
        ),
        (
            "vw_prc_receipt_header",
            "GoodsReceiptID",
            "GoodsReceipt|vw_prc_order_header",
            27683,
            "One record per goods receipt",
            "Preserve receipt chronology"
        ),
        (
            "vw_prc_receipt_line",
            "GoodsReceiptLineID",
            "GoodsReceiptLine|vw_prc_receipt_header",
            29597,
            "One record per receipt line",
            "Validate order and item consistency"
        ),
        (
            "vw_prc_order_fulfilment",
            "POLineID",
            "vw_prc_order_line|vw_prc_receipt_line",
            24842,
            "One record per purchase order line",
            "Aggregate eligible receipts before joining"
        ),
        (
            "vw_prc_delivery_performance",
            "PurchaseOrderID",
            "vw_prc_order_header|vw_prc_order_fulfilment",
            18832,
            "One record per purchase order",
            "Completion requires all order lines"
        ),
        (
            "vw_prc_invoice_header",
            "PurchaseInvoiceID",
            "PurchaseInvoice|vw_prc_supplier",
            40204,
            "One record per purchase invoice",
            "Separate subtotal tax and grand total"
        ),
        (
            "vw_prc_invoice_line",
            "PILineID",
            "PurchaseInvoiceLine|vw_prc_invoice_header",
            40648,
            "One record per purchase invoice line",
            "Retain non-PO invoice lines"
        ),
        (
            "vw_prc_three_way_matching",
            "PILineID",
            "vw_prc_invoice_line|vw_prc_order_line|vw_prc_receipt_line",
            40648,
            "One record per purchase invoice line",
            "Distinguish structural and commercial matching"
        ),
        (
            "vw_prc_purchase_price_variance",
            "PILineID",
            "vw_prc_three_way_matching|vw_prc_order_line",
            40648,
            "One record per purchase invoice line",
            "Retain eligibility flag and null ineligible variance"
        ),
        (
            "vw_prc_disbursement_payment",
            "DisbursementID",
            "DisbursementPayment|vw_prc_invoice_header",
            40127,
            "One record per disbursement",
            "Validate supplier and payment chronology"
        ),
        (
            "vw_prc_invoice_balance",
            "PurchaseInvoiceID",
            "vw_prc_invoice_header|vw_prc_disbursement_payment",
            40204,
            "One record per purchase invoice",
            "Use explicit cutoff and preaggregated payments"
        ),
        (
            "vw_prc_payables_ageing",
            "ReportingCutoff|AgeingBucket",
            "vw_prc_invoice_balance",
            None,
            "One record per observed ageing bucket",
            "Separate settled and outstanding balances"
        ),
        (
            "vw_prc_supplier_performance",
            "SupplierID",
            "vw_prc_supplier|vw_prc_order_header|"
            "vw_prc_delivery_performance|"
            "vw_prc_invoice_header|vw_prc_invoice_balance|"
            "vw_prc_disbursement_payment",
            110,
            "One record per supplier",
            "Preaggregate each fact independently"
        ),
        (
            "vw_prc_monthly_order_performance",
            "CalendarYear|CalendarMonth",
            "vw_prc_order_header",
            None,
            "One record per observed order month",
            "Use OrderDate"
        ),
        (
            "vw_prc_monthly_invoice_performance",
            "CalendarYear|CalendarMonth",
            "vw_prc_invoice_header",
            None,
            "One record per observed invoice month",
            "Use InvoiceDate"
        ),
        (
            "vw_prc_monthly_payment_performance",
            "CalendarYear|CalendarMonth",
            "vw_prc_disbursement_payment",
            None,
            "One record per observed payment month",
            "Use PaymentDate"
        )
    ]

    view_report = []
    dependency_report = []
    available_sources = set(business_tables)

    for index, specification in enumerate(
        specifications,
        start=1
    ):

        (
            view,
            key,
            dependencies,
            expected_records,
            grain,
            rule
        ) = specification

        dependency_names = dependencies.split("|")

        require(
            f"{view}: dependency order valid",
            all(
                dependency in available_sources
                for dependency in dependency_names
            )
        )

        view_report.append({
            "Run_ID": RUN_ID,
            "Creation_Order": index,
            "View_Name": view,
            "Proposed_Primary_Key": key,
            "Dependencies": dependencies,
            "Expected_Records": expected_records,
            "Analytical_Grain": grain,
            "Implementation_Rule": rule,
            "Reporting_Currency": "Unconfirmed",
            "Business_Approved": False,
            "Production_View_Created": False,
            "SQL_Definition_Validated": False
        })

        for dependency in dependency_names:

            dependency_report.append({
                "Run_ID": RUN_ID,
                "View_Name": view,
                "Dependency": dependency,
                "Dependency_Type": (
                    "Analytical view"
                    if dependency.startswith("vw_prc_")
                    else "Source table"
                ),
                "Dependency_Order_Valid": True
            })

        available_sources.add(view)

    require(
        "Twenty analytical views specified",
        len(view_report) == 20
    )

    require(
        "Proposed analytical view names are unique",
        len({
            row["View_Name"]
            for row in view_report
        }) == 20
    )

    save_report(
        "331_procurement_sql_view_specifications.csv",
        view_report
    )

    save_report(
        "332_procurement_sql_view_dependencies.csv",
        dependency_report
    )

    # --------------------------------------------------------
    # 3.14 KPI mapping and governance
    # --------------------------------------------------------

    section("KPI IMPLEMENTATION AND GOVERNANCE")

    previous_kpis = read_csv(
        VALIDATION /
        "310_procurement_kpi_definition_register.csv"
    )

    require(
        "Nine previous procurement KPI definitions",
        len(previous_kpis) == 9
    )

    kpi_view_mapping = {
        "PRC01": "vw_prc_order_header",
        "PRC02": "vw_prc_order_header",
        "PRC03": "vw_prc_order_header",
        "PRC04": "vw_prc_supplier_performance",
        "PRC05": "vw_prc_delivery_performance",
        "PRC06": "vw_prc_requisition_conversion",
        "PRC07": "vw_prc_purchase_price_variance",
        "PRC08": "vw_prc_invoice_balance",
        "PRC09": "vw_prc_invoice_balance"
    }

    kpi_report = []

    for row in previous_kpis:

        kpi_id = row["KPI_ID"]

        require(
            f"{kpi_id}: proposed SQL view mapping exists",
            kpi_id in kpi_view_mapping
        )

        kpi_report.append({
            "Run_ID": RUN_ID,
            "KPI_ID": kpi_id,
            "KPI_Name": row["KPI_Name"],
            "Proposed_View": kpi_view_mapping[kpi_id],
            "Analytical_Grain": row["Analytical_Grain"],
            "Calculation_Formula": row["Calculation_Formula"],
            "Interpretation_Limit": row["Interpretation_Limit"],
            "Technical_Status": "Provisional",
            "Original_Enterprise_KPI_Mapping_Approved": False,
            "Business_Approved": False,
            "KPI_Certified": False
        })

    save_report(
        "333_procurement_sql_kpi_mapping.csv",
        kpi_report
    )

    governance_items = [
        (
            "Currency",
            "Enterprise reporting currency remains unconfirmed."
        ),
        (
            "Quantity precision",
            "Receipt SQL REAL quantities are validated "
            "within a diagnostic tolerance of 0.00000001."
        ),
        (
            "Quantity aggregation",
            "Do not aggregate quantities across incompatible items."
        ),
        (
            "Price variance",
            "Exact Decimal line variance is reconciled; "
            "production SQL implementation requires a separate "
            "exact rounding validation."
        ),
        (
            "Delivery",
            "Incomplete orders are excluded from the "
            "completed-order on-time delivery denominator."
        ),
        (
            "Invoice balance",
            f"Provisional historical cutoff is {cutoff}."
        ),
        (
            "Payment timing",
            "PaymentDate is not necessarily bank clearance date."
        ),
        (
            "Supplier approval",
            "Current supplier approval does not establish "
            "historical approval compliance."
        ),
        (
            "Financial integration",
            "Ledger document-type and account mappings "
            "require semantic review."
        ),
        (
            "KPI mapping",
            "Original enterprise KPI register alignment "
            "remains outstanding."
        ),
        (
            "Join strategy",
            "Aggregate independent child facts before "
            "joining at a shared parent grain."
        ),
        (
            "Privacy",
            "Exclude supplier banking and personal contact "
            "information from analytical exports."
        ),
        (
            "Monetary policy",
            "Use validated integer minor units for "
            "additive monetary measures."
        ),
        (
            "Three-way matching",
            "Structural matches do not establish "
            "commercial approval."
        ),
        (
            "Status policy",
            "Business inclusion and exclusion rules "
            "remain provisional."
        )
    ]

    governance_report = []

    for index, (category, description) in enumerate(
        governance_items,
        start=1
    ):

        governance_report.append({
            "Run_ID": RUN_ID,
            "Review_ID": f"PRC-SQL-R{index:03d}",
            "Category": category,
            "Description": description,
            "Status": "Open - Review required",
            "Business_Approved": False
        })

        review(category, description)

    save_report(
        "334_procurement_sql_review_register.csv",
        governance_report
    )

    save_report(
        "335_procurement_sql_measure_reconciliation.csv",
        reconciliations
    )

    # --------------------------------------------------------
    # 3.15 Final reconciliation and preservation
    # --------------------------------------------------------

    section("FINAL TECHNICAL VALIDATION")

    require(
        "All independent measure reconciliations passed",
        all(
            row["Status"] == "PASS"
            for row in reconciliations
        )
    )

    METRICS["Procurement_Tables"] = len(
        table_report
    )

    METRICS["Procurement_Records"] = sum(
        row["Record_Count"]
        for row in table_report
    )

    METRICS["Procurement_Attributes"] = len(
        schema_report
    )

    METRICS["Receipt_Line_Reconciliations"] = len(
        receipt_report
    )

    METRICS["Delivery_Record_Reconciliations"] = len(
        delivery_report
    )

    METRICS["Invoice_Line_Reconciliations"] = len(
        matching_report
    )

    METRICS["Invoice_Balance_Reconciliations"] = len(
        balance_report
    )

    METRICS["Supplier_Reconciliations"] = len(
        supplier_report
    )

    METRICS["Monthly_Reconciliations"] = len(
        monthly_report
    )

    METRICS["Independent_Measure_Reconciliations"] = len(
        reconciliations
    )

    METRICS["Failed_Measure_Reconciliations"] = sum(
        row["Status"] == "FAIL"
        for row in reconciliations
    )

    METRICS["Proposed_Procurement_Views"] = len(
        view_report
    )

    METRICS["View_Dependencies"] = len(
        dependency_report
    )

    METRICS["Provisional_KPI_Mappings"] = len(
        kpi_report
    )

    METRICS["Ledger_Linkage_Candidates"] = sum(
        row["Identifier_Matches"] > 0
        for row in ledger_report
    )

    METRICS["Ledger_Account_Profile_Records"] = len(
        account_report
    )

    METRICS["Reporting_Cutoff"] = cutoff

    connection.close()
    connection = None

    after_hash = sha256(DATABASE)

    require(
        "Production database remains unchanged",
        before_hash == after_hash == EXPECTED_HASH
    )

    require(
        "Previous procurement certificate preserved",
        sha256(PREVIOUS_CERTIFICATE)
        == previous_certificate_hash
    )

    for row in evidence:

        require(
            f"Previous evidence preserved: {row['Evidence_File']}",
            sha256(
                VALIDATION /
                Path(row["Evidence_File"]).name
            ) == row["Actual_SHA256"]
        )

    require(
        "All technical controls passed",
        all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
    )

    overall_passed = True


# ============================================================
# 4. EXCEPTION MANAGEMENT
# ============================================================

except Exception as error:

    overall_passed = False

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Critical",
        "Category": "Execution",
        "Description": str(error),
        "Details": traceback.format_exc()
    })

    log("EXECUTION FAILED")
    log(str(error))
    log(traceback.format_exc())


finally:

    if connection is not None:

        connection.close()

    try:

        after_hash = sha256(DATABASE)

    except Exception:

        after_hash = ""

    if not before_hash or before_hash != after_hash:

        overall_passed = False


# ============================================================
# 5. FINAL VALIDATION REPORTS
# ============================================================

save_report(
    "336_procurement_sql_validation_controls.csv",
    CONTROLS,
    [
        "Run_ID",
        "Control",
        "Status",
        "Details"
    ]
)

save_report(
    "337_procurement_sql_validation_exceptions.csv",
    EXCEPTIONS,
    [
        "Run_ID",
        "Severity",
        "Category",
        "Description",
        "Details"
    ]
)

passed_controls = sum(
    row["Status"] == "PASS"
    for row in CONTROLS
)

failed_controls = sum(
    row["Status"] == "FAIL"
    for row in CONTROLS
)

critical_exceptions = sum(
    row["Severity"] == "Critical"
    for row in EXCEPTIONS
)

review_exceptions = sum(
    row["Severity"] == "Review"
    for row in EXCEPTIONS
)

overall_passed = (
    overall_passed
    and failed_controls == 0
    and critical_exceptions == 0
)

status = (
    "PASSED - PROCUREMENT SQL PREIMPLEMENTATION VALIDATED"
    if overall_passed
    else "FAILED - REVIEW REQUIRED"
)

completion = datetime.now().isoformat(
    timespec="seconds"
)

summary = [
    "=" * 78,
    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "PROCUREMENT SQL PREIMPLEMENTATION ASSESSMENT",
    "STAGE 4.7.4.3.1",
    "=" * 78,
    f"Run ID: {RUN_ID}",
    f"Previous metric definition run ID: {previous_run}",
    f"Status: {status}",
    "",
    "DATABASE PRESERVATION",
    "-" * 78,
    f"Production SHA256 Before: {before_hash}",
    f"Production SHA256 After: {after_hash}",
    f"Production Unchanged: {bool(before_hash) and before_hash == after_hash}",
    "",
    "PREIMPLEMENTATION RESULTS",
    "-" * 78
]

for key, value in METRICS.items():

    summary.append(
        f"{key.replace('_', ' ')}: {value}"
    )

summary.extend([
    "",
    "BUSINESS GOVERNANCE",
    "-" * 78,
    "Production Procurement Views Created: 0",
    "New Foreign Keys Created: 0",
    "Business Metric Approval Completed: False",
    "Procurement KPIs Certified: 0",
    "Enterprise Reporting Currency Confirmed: False",
    "Financial Integration Approved: False",
    "",
    "FINAL VALIDATION STATUS",
    "-" * 78,
    f"Validation Controls Assessed: {len(CONTROLS)}",
    f"Validation Controls Passed: {passed_controls}",
    f"Validation Controls Failed: {failed_controls}",
    f"Critical Exceptions: {critical_exceptions}",
    f"Review Exceptions: {review_exceptions}",
    f"Technical Validation Passed: {overall_passed}",
    f"Stage 4.7.4.3.1 Technically Completed: {overall_passed}",
    f"Ready For Procurement Development Setup: {overall_passed}",
    f"Execution Time Seconds: {time.perf_counter() - START:.2f}",
    f"Run Archive: {ARCHIVE}",
    f"Completion Date: {completion}",
    "=" * 78
])

summary_path = (
    ARCHIVE /
    "338_procurement_sql_preimplementation_summary.txt"
)

summary_path.write_text(
    "\n".join(summary),
    encoding="utf-8"
)

REPORTS[summary_path.name] = summary_path


# ============================================================
# 6. TECHNICAL CERTIFICATE
# ============================================================

certificate = {
    "Project": "Enterprise Business Health Intelligence",
    "Stage": "4.7.4.3.1",
    "Script": "25_procurement_sql_preimplementation.py",
    "Version": "1.0",
    "Run_ID": RUN_ID,
    "Previous_Metric_Definition_Run_ID": previous_run,
    "Status": status,
    "Production_Database": str(DATABASE),
    "Production_SHA256_Before": before_hash,
    "Production_SHA256_After": after_hash,
    "Production_Unchanged": (
        bool(before_hash)
        and before_hash == after_hash
    ),
    "Validation_Controls_Assessed": len(CONTROLS),
    "Validation_Controls_Passed": passed_controls,
    "Validation_Controls_Failed": failed_controls,
    "Critical_Exceptions": critical_exceptions,
    "Review_Exceptions": review_exceptions,
    "Technical_Validation_Passed": overall_passed,
    "Stage_4_7_4_3_1_Technically_Completed": overall_passed,
    "Ready_For_Procurement_Development_Setup": overall_passed,
    "Production_Procurement_Views_Created": 0,
    "New_Foreign_Keys_Created": 0,
    "Business_Metric_Approval_Completed": False,
    "Procurement_KPIs_Certified": 0,
    "Enterprise_Reporting_Currency_Confirmed": False,
    "Financial_Integration_Approved": False,
    "Preimplementation_Metrics": METRICS,
    "Validation_Report_SHA256": {
        filename: sha256(path)
        for filename, path in REPORTS.items()
    },
    "Completion_Date": completion
}

certificate_path = (
    ARCHIVE /
    "339_procurement_sql_preimplementation_certificate.json"
)

certificate_path.write_text(
    json.dumps(
        certificate,
        indent=4,
        default=str
    ),
    encoding="utf-8"
)

REPORTS[certificate_path.name] = certificate_path

log_path = (
    ARCHIVE /
    "340_procurement_sql_preimplementation_execution.log"
)

log_path.write_text(
    "\n".join(LOG),
    encoding="utf-8"
)

REPORTS[log_path.name] = log_path


# ============================================================
# 7. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

if overall_passed:

    existing = [
        filename
        for filename in REPORTS
        if (VALIDATION / filename).exists()
    ]

    if existing:

        log(
            "PUBLICATION BLOCKED: Existing canonical "
            "validation evidence detected."
        )

        log(str(existing))

        log_path.write_text(
            "\n".join(LOG),
            encoding="utf-8"
        )

        print("\n".join(summary))

        print("Evidence Publication Completed: False")
        print(f"Archived evidence: {ARCHIVE}")

        raise SystemExit(2)

    published = []

    try:

        # Publish certificate last so it cannot appear
        # before the supporting reports are copied.

        publication_order = [
            name
            for name in REPORTS
            if name != certificate_path.name
        ]

        publication_order.append(
            certificate_path.name
        )

        for filename in publication_order:

            source = REPORTS[filename]

            destination = VALIDATION / filename

            with source.open("rb") as input_file:

                with destination.open("xb") as output_file:

                    published.append(destination)

                    shutil.copyfileobj(
                        input_file,
                        output_file
                    )

            if sha256(destination) != sha256(source):

                raise RuntimeError(
                    f"Publication checksum mismatch: {filename}"
                )

        log(
            "Procurement SQL preimplementation "
            "evidence published successfully"
        )

    except Exception as error:

        for destination in published:

            destination.unlink(missing_ok=True)

        log(f"Evidence publication failed: {error}")

        log(
            "Newly published files rolled back. "
            "Archived evidence preserved."
        )

        log_path.write_text(
            "\n".join(LOG),
            encoding="utf-8"
        )

        raise SystemExit(2)

else:

    log(
        "Failed execution retained in archive. "
        "Previous canonical evidence was not overwritten."
    )


# ============================================================
# 8. FINAL EXECUTION SUMMARY
# ============================================================

print()
print("\n".join(summary))

print(
    f"Evidence Publication Completed: {overall_passed}"
)

print(f"Archived evidence: {ARCHIVE}")

if overall_passed:

    print(
        "\nNEXT STAGE: "
        "4.7.4.3.2A - Procurement Development Setup"
    )

else:

    print(
        "\nREVIEW REQUIRED BEFORE PROCEEDING"
    )

raise SystemExit(
    0 if overall_passed else 1
)
