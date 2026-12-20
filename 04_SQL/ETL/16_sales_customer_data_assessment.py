"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.3.1
Sales and Customer Data Structure Assessment

Script: 16_sales_customer_data_assessment.py
Version: 2.0

Database access: READ ONLY

Outputs:
    Validation files 147–160

Purpose:
    Establish the technical foundation for Sales,
    Customer and Service Management analytics.
============================================================
"""

import csv
import hashlib
import os
import re
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, getcontext
from collections import Counter, defaultdict


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = ROOT / "04_SQL" / "Validation"

VALIDATION.mkdir(parents=True, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

START_TIME = datetime.now()

EXPECTED_TABLES = 82
EXPECTED_RECORDS = 2270230
EXPECTED_COLUMNS = 922
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_SALES_TABLES = 25
EXPECTED_SALES_RECORDS = 180546
EXPECTED_SALES_COLUMNS = 288

EXPECTED_LEDGER_TOTAL = Decimal("731949908.31")

FINANCIAL_VIEWS = {
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
}


# ============================================================
# 2. SALES BUSINESS PROCESS CLASSIFICATION
# ============================================================

SALES_GROUPS = {

    "Customer Management": [
        "Customer"
    ],

    "Sales and Order Management": [
        "SalesOrder",
        "SalesOrderLine",
        "SalesInvoice",
        "SalesInvoiceLine"
    ],

    "Shipment and Fulfilment": [
        "Shipment",
        "ShipmentLine"
    ],

    "Returns and Refunds": [
        "SalesReturn",
        "SalesReturnLine",
        "CreditMemo",
        "CreditMemoLine",
        "CustomerRefund"
    ],

    "Service Management": [
        "ServiceEngagement",
        "ServiceEngagementAssignment",
        "ServiceTimeEntry",
        "ServiceBillingLine"
    ],

    "Pricing and Promotions": [
        "PromotionProgram",
        "PriceList",
        "PriceListLine",
        "PriceOverrideApproval"
    ],

    "Sales Commissions": [
        "SalesCommissionAccrual",
        "SalesCommissionAdjustment",
        "SalesCommissionPayment",
        "SalesCommissionPaymentLine",
        "SalesCommissionRate"
    ]
}

SALES_TABLES = [
    table
    for tables in SALES_GROUPS.values()
    for table in tables
]

TABLE_GROUP = {
    table: group
    for group, tables in SALES_GROUPS.items()
    for table in tables
}

SUPPORTING_TABLES = [
    "Item",
    "Employee",
    "Warehouse",
    "Account",
    "GLEntry",
    "CashReceipt",
    "CashReceiptApplication",
    "CostCenter"
]


# ============================================================
# 3. OUTPUT FILES
# ============================================================

OUTPUT_NAMES = {

    "tables":
        "147_sales_table_assessment.csv",

    "attributes":
        "148_sales_attribute_assessment.csv",

    "grain":
        "149_sales_transaction_grain_assessment.csv",

    "status":
        "150_sales_status_assessment.csv",

    "temporal":
        "151_sales_temporal_coverage.csv",

    "monetary":
        "152_sales_monetary_assessment.csv",

    "customer":
        "153_sales_customer_profile.csv",

    "relationships":
        "154_sales_relationship_assessment.csv",

    "financial":
        "155_sales_financial_reconciliation.csv",

    "kpis":
        "156_sales_kpi_feasibility.csv",

    "controls":
        "157_sales_assessment_controls.csv",

    "exceptions":
        "158_sales_assessment_exceptions.csv",

    "summary":
        "159_sales_assessment_summary.txt",

    "log":
        "160_sales_assessment_execution.log"
}

OUTPUTS = {
    key: VALIDATION / name
    for key, name in OUTPUT_NAMES.items()
}


# ============================================================
# 4. EXECUTION STATE
# ============================================================

reports = {
    key: []
    for key in OUTPUTS
    if key not in {"summary", "log"}
}

schemas = {}
table_counts = {}
primary_keys = {}
source_types = {}
attribute_lookup = {}
declared_relationships = []

connection = None

phase = "Initialisation"

database_hash_before = None
database_hash_after = None
certified_hash = None

execution_completed = False
reports_generated = False

sales_records = 0
sales_columns = 0

numeric_failures = 0
temporal_failures = 0

customer_count = 0
customers_with_orders = 0
customers_without_orders = 0
repeat_customers = 0
matched_orders = 0


# ============================================================
# 5. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)

    with OUTPUTS["log"].open(
        "a", encoding="utf-8"
    ) as file:

        file.write(line + "\n")
        file.flush()


def issue(priority, message):

    reports["exceptions"].append({

        "Run_ID": RUN_ID,
        "Phase": phase,
        "Priority": priority,
        "Issue": str(message)
    })

    log(f"{priority.upper()}: {message}")


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    reports["controls"].append({

        "Run_ID": RUN_ID,
        "Phase": phase,
        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed
    })

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

        issue("Critical", message)

        if fatal:
            raise RuntimeError(message)

    return passed


def add_report(key, **values):

    reports[key].append({
        "Run_ID": RUN_ID,
        **values
    })


def qi(value):

    return '"' + str(value).replace('"', '""') + '"'


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def sidecars(path):

    return [
        str(Path(str(path) + suffix))

        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )

        if Path(str(path) + suffix).exists()
    ]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def summary_value(text, label):

    values = re.findall(
        r"^" + re.escape(label)
        + r":[ \t]*(.*?)[ \t]*$",
        text,
        flags=re.MULTILINE
    )

    values = [
        value.strip()
        for value in values
    ]

    if not values:

        raise RuntimeError(
            f"Missing certification field: {label}"
        )

    if len(set(values)) != 1:

        raise RuntimeError(
            f"Conflicting certification values: {label}"
        )

    return values[-1]


def normalise(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def find_column(table, candidates):

    lookup = {
        normalise(column["name"]): column["name"]
        for column in schemas.get(table, [])
    }

    for candidate in candidates:

        if normalise(candidate) in lookup:

            return lookup[normalise(candidate)]

    return None


def missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def decimal_value(value):

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite numeric value: {value}"
        )

    return result


def decimal_text(value):

    if value is None:
        return ""

    return format(value, "f")


def pct(numerator, denominator):

    if denominator == 0:
        return ""

    return format(
        Decimal(numerator)
        / Decimal(denominator)
        * Decimal("100"),
        ".6f"
    )


def numeric_type(source_type):

    return (
        source_type.startswith("DECIMAL")
        or source_type.startswith("NUMERIC")
        or source_type in {
            "BIGINT",
            "INTEGER",
            "INT",
            "SMALLINT"
        }
    )


def parse_date(value, source_type):

    text = str(value)

    if source_type == "DATE":

        if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", text
        ):

            raise ValueError(
                f"Invalid date format: {text}"
            )

        return date.fromisoformat(text)

    if source_type == "TIMESTAMP":

        return datetime.fromisoformat(
            text.replace("Z", "+00:00")
        ).date()

    raise ValueError(
        f"Unsupported temporal type: {source_type}"
    )


def numeric_role(column):

    name = normalise(column)

    if any(
        token in name
        for token in [
            "percent",
            "percentage",
            "ratio",
            "taxrate",
            "discountrate",
            "commissionrate"
        ]
    ):

        return "Rate or percentage candidate"

    if name.endswith("rate"):

        return "Rate candidate"

    if any(
        token in name
        for token in [
            "quantity",
            "qty",
            "hours",
            "minutes",
            "duration",
            "count"
        ]
    ):

        return "Operational quantity candidate"

    if any(
        token in name
        for token in [
            "unitprice",
            "unitcost",
            "hourlyprice",
            "hourlycost"
        ]
    ):

        return "Unit monetary value candidate"

    if any(
        token in name
        for token in [
            "amount",
            "revenue",
            "price",
            "cost",
            "subtotal",
            "totalvalue",
            "ordertotal",
            "invoicetotal",
            "balance",
            "refund",
            "freight",
            "discount",
            "tax",
            "commission",
            "payment",
            "credit",
            "debit"
        ]
    ):

        return "Monetary value candidate"

    return "Other numeric attribute"


def attribute_role(column, source_type, pk):

    name = normalise(column)

    if pk:
        return "Primary key"

    if name.endswith("id"):
        return "Identifier candidate"

    if source_type in {"DATE", "TIMESTAMP"}:
        return "Temporal attribute"

    if numeric_type(source_type):
        return numeric_role(column)

    if any(
        token in name
        for token in [
            "status",
            "state",
            "type",
            "category",
            "method",
            "reason",
            "isactive"
        ]
    ):

        return "Categorical attribute candidate"

    return "Descriptive attribute"


def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    os.replace(temporary, path)


def write_report(key, default_fields):

    rows = reports[key]

    fields = list(default_fields)

    for row in rows:

        for field in row:

            if field not in fields:
                fields.append(field)

    path = OUTPUTS[key]

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)

    os.replace(temporary, path)

    log(f"Report saved: {path.name}")


# ============================================================
# 6. PROPOSED TRANSACTION GRAINS
# ============================================================

GRAINS = {

    "Customer":
        "One customer master record",

    "SalesOrder":
        "One sales order header",

    "SalesOrderLine":
        "One sales order line",

    "SalesInvoice":
        "One sales invoice header",

    "SalesInvoiceLine":
        "One sales invoice line",

    "Shipment":
        "One shipment header",

    "ShipmentLine":
        "One shipment line",

    "SalesReturn":
        "One sales return header",

    "SalesReturnLine":
        "One sales return line",

    "CreditMemo":
        "One credit memo header",

    "CreditMemoLine":
        "One credit memo line",

    "CustomerRefund":
        "One customer refund record",

    "ServiceEngagement":
        "One service engagement",

    "ServiceEngagementAssignment":
        "One service engagement assignment",

    "ServiceTimeEntry":
        "One service time entry",

    "ServiceBillingLine":
        "One service billing line",

    "PromotionProgram":
        "One promotion program",

    "PriceList":
        "One price list header",

    "PriceListLine":
        "One price list line",

    "PriceOverrideApproval":
        "One price override approval",

    "SalesCommissionAccrual":
        "One sales commission accrual",

    "SalesCommissionAdjustment":
        "One sales commission adjustment",

    "SalesCommissionPayment":
        "One commission payment header",

    "SalesCommissionPaymentLine":
        "One commission payment line",

    "SalesCommissionRate":
        "One commission rate record"
}


# ============================================================
# 7. SALES KPI CATALOGUE
# ============================================================

KPI_DEFINITIONS = [

    (
        "SAL01",
        "Total sales order value",
        ["SalesOrder", "SalesOrderLine"],
        "Sum of eligible sales order values",
        "Order status, tax, discounts and currency"
    ),

    (
        "SAL02",
        "Total sales orders",
        ["SalesOrder"],
        "Count of distinct eligible orders",
        "Cancelled and draft order treatment"
    ),

    (
        "SAL03",
        "Average order value",
        ["SalesOrder", "SalesOrderLine"],
        "Eligible order value / eligible order count",
        "Consistent transaction population"
    ),

    (
        "SAL04",
        "Sales growth rate",
        ["SalesOrder", "SalesOrderLine"],
        "(Current value - prior value) / prior value",
        "Comparable reporting periods"
    ),

    (
        "SAL05",
        "Active customers",
        ["Customer", "SalesOrder"],
        "Distinct customers with eligible orders",
        "Activity definition and reporting window"
    ),

    (
        "SAL06",
        "Repeat purchase rate",
        ["Customer", "SalesOrder"],
        "Repeat purchasing customers / purchasing customers",
        "Eligible orders and observation period"
    ),

    (
        "SAL07",
        "Customer retention rate",
        ["Customer", "SalesOrder"],
        "Returning prior-period customers / prior-period customers",
        "Customer cohorts and comparable periods"
    ),

    (
        "SAL08",
        "Revenue concentration",
        ["Customer", "SalesInvoice", "SalesInvoiceLine"],
        "Customer eligible revenue / total eligible revenue",
        "Revenue recognition and credit treatment"
    ),

    (
        "SAL09",
        "Sales return rate",
        ["SalesReturn", "SalesReturnLine", "SalesOrderLine"],
        "Returned quantity or value / eligible sales",
        "Original transaction linkage"
    ),

    (
        "SAL10",
        "Discount rate",
        ["SalesOrderLine"],
        "Discount amount / pre-discount sales value",
        "Discount field semantics and weighting"
    ),

    (
        "SAL11",
        "Order fulfilment rate",
        ["SalesOrder", "SalesOrderLine", "Shipment", "ShipmentLine"],
        "Fulfilled eligible quantity / ordered eligible quantity",
        "Partial shipments and cancellations"
    ),

    (
        "SAL12",
        "Service billing revenue",
        ["ServiceEngagement", "ServiceBillingLine"],
        "Sum of eligible service billing amounts",
        "Billing status and invoice overlap"
    )
]


# ============================================================
# 8. MAIN EXECUTION
# ============================================================

try:

    log("=" * 70)
    log("SALES AND CUSTOMER DATA STRUCTURE ASSESSMENT")
    log(f"Run ID: {RUN_ID}")
    log("=" * 70)

    write_text(
        OUTPUTS["summary"],
        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # ========================================================
    # 9. PREREQUISITE VALIDATION
    # ========================================================

    phase = "Prerequisite validation"

    check(
        "Production database exists",
        True,
        DATABASE.is_file()
    )

    finance_path = (
        VALIDATION
        / "145_final_financial_certification_summary.txt"
    )

    check(
        "Financial certification exists",
        True,
        finance_path.is_file()
    )

    finance_summary = finance_path.read_text(
        encoding="utf-8-sig"
    )

    for label in [

        "Final financial reconciliation passed",

        "Finance and Accounting technically certified",

        "Stage 4.7.2 technically completed",

        "Ready for Stage 4.7.3 Sales and Customer Management",

        "Production database unchanged"
    ]:

        check(
            f"Previous certification: {label}",
            "True",
            summary_value(finance_summary, label)
        )

    certified_hash = summary_value(
        finance_summary,
        "Database checksum after"
    ).upper()

    check(
        "Certified checksum format",
        True,
        bool(re.fullmatch(
            r"[A-F0-9]{64}",
            certified_hash
        ))
    )

    check(
        "Production database sidecars absent",
        [],
        sidecars(DATABASE)
    )

    database_hash_before = sha256_file(DATABASE)

    check(
        "Production database matches certification",
        certified_hash,
        database_hash_before
    )


    # ========================================================
    # 10. SOURCE TYPE METADATA
    # ========================================================

    phase = "Source type metadata"

    metadata_path = (
        VALIDATION
        / "06_sqlite_column_type_mapping.csv"
    )

    check(
        "SQLite column type mapping exists",
        True,
        metadata_path.is_file()
    )

    for row in read_csv(metadata_path):

        key = (
            row["Table_Name"],
            row["Column_Name"]
        )

        if key in source_types:

            raise RuntimeError(
                f"Duplicate metadata: {key}"
            )

        source_types[key] = (
            row["Validated_Source_Type"]
            .strip()
            .upper()
        )

    check(
        "Enterprise type metadata coverage",
        EXPECTED_COLUMNS,
        len(source_types)
    )


    # ========================================================
    # 11. READ-ONLY DATABASE CONNECTION
    # ========================================================

    phase = "Database integrity"

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 120000")
    connection.execute("PRAGMA temp_store = FILE")
    connection.execute("BEGIN")

    check(
        "Read-only protection enabled",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    check(
        "Database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    check(
        "Foreign-key violations",
        0,
        sum(
            1
            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )
    )

    business_tables = [

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
              AND name NOT GLOB 'audit_*'
            ORDER BY name
        """)
    ]

    check(
        "Enterprise business tables",
        EXPECTED_TABLES,
        len(business_tables)
    )

    views = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_fin_*'
        """)
    }

    check(
        "Certified financial views preserved",
        FINANCIAL_VIEWS,
        views
    )

    for table in business_tables:

        schemas[table] = [

            dict(row)

            for row in connection.execute(
                f"PRAGMA table_info({qi(table)})"
            )
        ]

        table_counts[table] = connection.execute(
            f"SELECT COUNT(*) FROM {qi(table)}"
        ).fetchone()[0]

        primary_keys[table] = [

            column["name"]

            for column in sorted(
                schemas[table],
                key=lambda item: item["pk"]
            )

            if column["pk"] > 0
        ]

        for row in connection.execute(
            f"PRAGMA foreign_key_list({qi(table)})"
        ):

            declared_relationships.append({

                "Parent_Table": row["table"],
                "Parent_Key": row["to"],
                "Child_Table": table,
                "Child_Key": row["from"],
                "Constraint_ID": row["id"],
                "Constraint_Sequence": row["seq"]
            })

    check(
        "Enterprise source records preserved",
        EXPECTED_RECORDS,
        sum(table_counts.values())
    )

    check(
        "Enterprise source columns preserved",
        EXPECTED_COLUMNS,
        sum(
            len(columns)
            for columns in schemas.values()
        )
    )

    check(
        "Enterprise foreign-key constraints preserved",
        EXPECTED_FOREIGN_KEYS,
        len({
            (
                row["Child_Table"],
                row["Constraint_ID"]
            )
            for row in declared_relationships
        })
    )

    check(
        "All sales tables available",
        set(SALES_TABLES),
        set(SALES_TABLES) & set(business_tables)
    )

    check(
        "Supporting tables available",
        set(SUPPORTING_TABLES),
        set(SUPPORTING_TABLES) & set(business_tables)
    )

    sales_records = sum(
        table_counts[table]
        for table in SALES_TABLES
    )

    sales_columns = sum(
        len(schemas[table])
        for table in SALES_TABLES
    )

    check(
        "Sales table count",
        EXPECTED_SALES_TABLES,
        len(SALES_TABLES)
    )

    check(
        "Sales source records",
        EXPECTED_SALES_RECORDS,
        sales_records
    )

    check(
        "Sales source columns",
        EXPECTED_SALES_COLUMNS,
        sales_columns
    )


    # ========================================================
    # 12. TABLE AND ATTRIBUTE PROFILING
    # ========================================================

    phase = "Table and attribute profiling"

    for index, table in enumerate(
        SALES_TABLES, start=1
    ):

        log(
            f"Assessing table {index}/25: {table}"
        )

        columns = schemas[table]
        record_count = table_counts[table]
        pk = primary_keys[table]

        check(
            f"{table}: primary key defined",
            True,
            bool(pk)
        )

        pk_expression = ", ".join(
            qi(column) for column in pk
        )

        null_expression = " OR ".join(

            f"{qi(column)} IS NULL "
            f"OR TRIM(CAST({qi(column)} AS TEXT)) = ''"

            for column in pk
        )

        missing_pk = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {qi(table)}
            WHERE {null_expression}
            """
        ).fetchone()[0]

        duplicate_pk = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {pk_expression}
                FROM {qi(table)}
                GROUP BY {pk_expression}
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]

        check(
            f"{table}: missing primary keys",
            0,
            missing_pk
        )

        check(
            f"{table}: duplicate primary-key groups",
            0,
            duplicate_pk
        )

        table_missing = 0
        table_empty = 0
        table_numeric = 0
        table_temporal = 0
        table_monetary = 0

        for column in columns:

            name = column["name"]
            identifier = qi(name)

            source_type = source_types[
                (table, name)
            ]

            null_count = 0
            blank_count = 0
            distinct_values = set()

            for row in connection.execute(
                f"""
                SELECT {identifier}
                FROM {qi(table)}
                """
            ):

                value = row[0]

                if value is None:

                    null_count += 1

                elif str(value).strip() == "":

                    blank_count += 1

                else:

                    distinct_values.add(value)

            missing_count = (
                null_count + blank_count
            )

            populated = (
                record_count - missing_count
            )

            role = attribute_role(
                name,
                source_type,
                name in pk
            )

            table_missing += missing_count

            table_empty += int(populated == 0)

            table_numeric += int(
                numeric_type(source_type)
            )

            table_temporal += int(
                source_type in {"DATE", "TIMESTAMP"}
            )

            table_monetary += int(
                role in {
                    "Monetary value candidate",
                    "Unit monetary value candidate"
                }
            )

            result = {

                "Run_ID": RUN_ID,

                "Business_Group":
                    TABLE_GROUP[table],

                "Table_Name":
                    table,

                "Column_Name":
                    name,

                "Column_Position":
                    column["cid"] + 1,

                "Validated_Source_Type":
                    source_type,

                "SQLite_Storage_Type":
                    column["type"],

                "Primary_Key":
                    name in pk,

                "Declared_Foreign_Key":
                    any(
                        row["Child_Table"] == table
                        and row["Child_Key"] == name
                        for row in declared_relationships
                    ),

                "Record_Count":
                    record_count,

                "Null_Records":
                    null_count,

                "Blank_Text_Records":
                    blank_count,

                "Missing_Records":
                    missing_count,

                "Missing_Percentage":
                    pct(missing_count, record_count),

                "Populated_Records":
                    populated,

                "Distinct_Populated_Values":
                    len(distinct_values),

                "Entirely_Empty":
                    populated == 0,

                "Proposed_Analytical_Role":
                    role,

                "Business_Semantics_Approved":
                    False
            }

            reports["attributes"].append(result)

            attribute_lookup[(table, name)] = result

        add_report(
            "tables",

            Business_Group=TABLE_GROUP[table],
            Table_Name=table,
            Record_Count=record_count,
            Column_Count=len(columns),

            Total_Cells=record_count * len(columns),

            Missing_Cells=table_missing,

            Missing_Percentage=pct(
                table_missing,
                record_count * len(columns)
            ),

            Entirely_Empty_Columns=table_empty,
            Numeric_Columns=table_numeric,
            Temporal_Columns=table_temporal,
            Potential_Monetary_Columns=table_monetary,

            Primary_Key=" + ".join(pk),

            Primary_Key_Valid=(
                missing_pk == 0
                and duplicate_pk == 0
            ),

            Proposed_Transaction_Grain=GRAINS[table],

            Technical_Profile_Completed=True,

            Business_Grain_Approved=False
        )

        add_report(
            "grain",

            Table_Name=table,

            Business_Group=TABLE_GROUP[table],

            Proposed_Grain=GRAINS[table],

            Primary_Key=" + ".join(pk),

            Record_Count=record_count,

            Missing_Primary_Keys=missing_pk,

            Duplicate_Primary_Key_Groups=duplicate_pk,

            Technical_Row_Uniqueness_Validated=(
                missing_pk == 0
                and duplicate_pk == 0
            ),

            Business_Transaction_Grain_Confirmed=False,

            Aggregation_Restriction=(
                "Do not combine header and line amounts "
                "without reconciliation."
            )
        )

    check(
        "Sales table profiling coverage",
        EXPECTED_SALES_TABLES,
        len(reports["tables"])
    )

    check(
        "Sales attribute profiling coverage",
        EXPECTED_SALES_COLUMNS,
        len(reports["attributes"])
    )


    # ========================================================
    # 13. STATUS AND CATEGORY ASSESSMENT
    # ========================================================

    phase = "Status and category assessment"

    for attribute in reports["attributes"]:

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        name = normalise(column)

        if name.endswith("id"):
            continue

        if not any(
            token in name
            for token in [
                "status",
                "state",
                "type",
                "category",
                "method",
                "reason",
                "isactive"
            ]
        ):

            continue

        if attribute["Distinct_Populated_Values"] > 100:

            issue(
                "Review",
                f"{table}.{column}: high-cardinality "
                "categorical field requires review."
            )

            continue

        observed_total = 0

        for row in connection.execute(
            f"""
            SELECT
                {qi(column)} AS CategoryValue,
                COUNT(*) AS RecordCount
            FROM {qi(table)}
            GROUP BY {qi(column)}
            ORDER BY RecordCount DESC
            """
        ):

            count = row["RecordCount"]

            observed_total += count

            add_report(
                "status",

                Business_Group=TABLE_GROUP[table],
                Table_Name=table,
                Column_Name=column,

                Observed_Value=(
                    ""
                    if row["CategoryValue"] is None
                    else row["CategoryValue"]
                ),

                Is_Null=row["CategoryValue"] is None,

                Record_Count=count,

                Percentage_Of_Table=pct(
                    count,
                    table_counts[table]
                ),

                Eligible_For_KPI="Pending definition",

                Business_Status_Approved=False
            )

        check(
            f"{table}.{column}: category reconciliation",
            table_counts[table],
            observed_total
        )


    # ========================================================
    # 14. TEMPORAL COVERAGE
    # ========================================================

    phase = "Temporal coverage assessment"

    for attribute in reports["attributes"]:

        source_type = attribute[
            "Validated_Source_Type"
        ]

        if source_type not in {
            "DATE", "TIMESTAMP"
        }:

            continue

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        minimum = None
        maximum = None

        years = Counter()
        months = Counter()

        invalid = 0
        populated = 0

        for row in connection.execute(
            f"""
            SELECT {qi(column)}
            FROM {qi(table)}
            """
        ):

            value = row[0]

            if missing(value):
                continue

            populated += 1

            try:

                parsed = parse_date(
                    value, source_type
                )

                if minimum is None or parsed < minimum:
                    minimum = parsed

                if maximum is None or parsed > maximum:
                    maximum = parsed

                years[parsed.year] += 1

                months[
                    f"{parsed.year:04d}-{parsed.month:02d}"
                ] += 1

            except (
                ValueError,
                TypeError,
                OverflowError
            ):

                invalid += 1

        temporal_failures += invalid

        add_report(
            "temporal",

            Table_Name=table,
            Column_Name=column,
            Source_Type=source_type,

            Populated_Records=populated,

            Invalid_Temporal_Values=invalid,

            Earliest_Date=(
                minimum.isoformat()
                if minimum else ""
            ),

            Latest_Date=(
                maximum.isoformat()
                if maximum else ""
            ),

            Observed_Years="; ".join(
                str(year)
                for year in sorted(years)
            ),

            Observed_Month_Count=len(months),

            Year_Record_Distribution="; ".join(
                f"{year}: {count}"
                for year, count in sorted(years.items())
            ),

            Month_Record_Distribution="; ".join(
                f"{month}: {count}"
                for month, count in sorted(months.items())
            ),

            Period_Completeness_Confirmed=False,

            Reporting_Date_Approved=False
        )

        check(
            f"{table}.{column}: temporal population",
            attribute["Populated_Records"],
            populated
        )

        check(
            f"{table}.{column}: temporal parse failures",
            0,
            invalid
        )


    # ========================================================
    # 15. EXACT NUMERIC AND MONETARY PROFILING
    # ========================================================

    phase = "Numeric and monetary profiling"

    for attribute in reports["attributes"]:

        source_type = attribute[
            "Validated_Source_Type"
        ]

        if not numeric_type(source_type):
            continue

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        role = numeric_role(column)

        total = Decimal("0")
        absolute_total = Decimal("0")

        minimum = None
        maximum = None

        negative = 0
        positive = 0
        zero = 0

        populated = 0
        invalid = 0
        max_scale = 0

        minor_compatible = True

        minor_total = 0
        minor_absolute_total = 0

        sqlite_conversion_failures = 0

        for row in connection.execute(
            f"""
            SELECT
                {qi(column)} AS OriginalValue,
                CAST(
                    ROUND(
                        CAST({qi(column)} AS REAL) * 100,
                        0
                    ) AS INTEGER
                ) AS SQLiteMinor
            FROM {qi(table)}
            """
        ):

            value = row["OriginalValue"]

            if missing(value):
                continue

            populated += 1

            try:

                amount = decimal_value(value)

                if source_type in {
                    "BIGINT",
                    "INTEGER",
                    "INT",
                    "SMALLINT"
                }:

                    if amount != amount.to_integral_value():

                        raise ValueError(
                            "Noninteger value in integer field"
                        )

                total += amount
                absolute_total += abs(amount)

                if minimum is None or amount < minimum:
                    minimum = amount

                if maximum is None or amount > maximum:
                    maximum = amount

                negative += int(amount < 0)
                positive += int(amount > 0)
                zero += int(amount == 0)

                max_scale = max(
                    max_scale,
                    max(
                        0,
                        -amount.as_tuple().exponent
                    )
                )

                scaled = amount * Decimal("100")

                if scaled != scaled.to_integral_value():

                    minor_compatible = False

                else:

                    exact_minor = int(scaled)

                    minor_total += exact_minor

                    minor_absolute_total += abs(
                        exact_minor
                    )

                    if row["SQLiteMinor"] != exact_minor:

                        sqlite_conversion_failures += 1

            except (
                ValueError,
                ArithmeticError,
                TypeError
            ):

                invalid += 1

        numeric_failures += invalid

        real_total = connection.execute(
            f"""
            SELECT SUM(
                CAST({qi(column)} AS REAL)
            )
            FROM {qi(table)}
            """
        ).fetchone()[0]

        real_difference = ""

        if real_total is not None:

            real_difference = decimal_text(
                Decimal(str(real_total)) - total
            )

        integer_safe = (

            populated > 0

            and invalid == 0

            and minor_compatible

            and minor_absolute_total
                <= 9223372036854775807
        )

        monetary_candidate = role in {

            "Monetary value candidate",

            "Unit monetary value candidate"
        }

        add_report(
            "monetary",

            Table_Name=table,
            Column_Name=column,

            Validated_Source_Type=source_type,

            Proposed_Measure_Role=role,

            Potential_Monetary_Field=monetary_candidate,

            Populated_Records=populated,

            Invalid_Numeric_Values=invalid,

            Negative_Values=negative,
            Positive_Values=positive,
            Zero_Values=zero,

            Minimum_Value=decimal_text(minimum),
            Maximum_Value=decimal_text(maximum),

            Exact_Diagnostic_Total=(
                decimal_text(total)
                if populated else ""
            ),

            Exact_Absolute_Total=decimal_text(
                absolute_total
            ),

            Maximum_Observed_Decimal_Scale=max_scale,

            Two_Decimal_Scaling_Compatible=(
                minor_compatible
                if populated else False
            ),

            Integer_Minor_Unit_Total=(
                minor_total
                if integer_safe else ""
            ),

            Integer_Aggregation_Range_Safe=integer_safe,

            SQLite_Conversion_Failures=(
                sqlite_conversion_failures
            ),

            SQLite_Minor_Conversion_Validated=(
                integer_safe
                and sqlite_conversion_failures == 0
            ),

            SQLite_REAL_Diagnostic_Total=real_total,

            SQLite_REAL_Difference=real_difference,

            Reporting_Currency_Confirmed=False,

            Aggregation_Business_Approved=False
        )

        check(
            f"{table}.{column}: numeric population",
            attribute["Populated_Records"],
            populated
        )

        check(
            f"{table}.{column}: numeric parse failures",
            0,
            invalid
        )

        if (
            monetary_candidate
            and populated
            and not integer_safe
        ):

            issue(
                "Review",
                f"{table}.{column}: two-decimal scaling "
                "requires alternative treatment."
            )

        if (
            monetary_candidate
            and sqlite_conversion_failures
        ):

            issue(
                "Review",
                f"{table}.{column}: SQLite minor-unit "
                "conversion differs from exact Decimal."
            )


    # ========================================================
    # 16. CUSTOMER ACTIVITY PROFILE
    # ========================================================

    phase = "Customer activity profiling"

    customer_id = find_column(
        "Customer",
        ["CustomerID"]
    )

    order_customer = find_column(
        "SalesOrder",
        ["CustomerID"]
    )

    order_id = find_column(
        "SalesOrder",
        ["SalesOrderID", "OrderID"]
    )

    order_date = find_column(
        "SalesOrder",
        ["OrderDate", "SalesOrderDate"]
    )

    order_status = find_column(
        "SalesOrder",
        ["Status", "OrderStatus", "SalesOrderStatus"]
    )

    check(
        "Customer identifier available",
        True,
        customer_id is not None
    )

    check(
        "Order customer identifier available",
        True,
        order_customer is not None
    )

    check(
        "Order identifier available",
        True,
        order_id is not None
    )

    check(
        "Order identifier is primary key",
        [order_id],
        primary_keys["SalesOrder"]
    )

    customer_ids = {

        str(row[0])

        for row in connection.execute(
            f"SELECT {qi(customer_id)} FROM Customer"
        )
    }

    customer_count = len(customer_ids)

    order_counts = Counter()

    customer_dates = defaultdict(list)

    customer_years = defaultdict(Counter)

    customer_statuses = defaultdict(Counter)

    missing_customer = 0
    unmatched_customer = 0

    date_expression = (
        qi(order_date)
        if order_date else "NULL"
    )

    status_expression = (
        qi(order_status)
        if order_status else "NULL"
    )

    if order_date is None:

        issue(
            "Review",
            "Sales order reporting date requires mapping."
        )

    for row in connection.execute(
        f"""
        SELECT
            {qi(order_id)} AS OrderID,
            {qi(order_customer)} AS CustomerID,
            {date_expression} AS OrderDate,
            {status_expression} AS OrderStatus
        FROM SalesOrder
        """
    ):

        value = row["CustomerID"]

        if missing(value):

            missing_customer += 1
            continue

        key = str(value)

        if key not in customer_ids:

            unmatched_customer += 1
            continue

        order_counts[key] += 1

        if not missing(row["OrderDate"]):

            try:

                parsed = date.fromisoformat(
                    str(row["OrderDate"])[:10]
                )

                customer_dates[key].append(parsed)

                customer_years[key][parsed.year] += 1

            except ValueError:

                issue(
                    "Review",
                    f"Order date requires review: "
                    f"{row['OrderID']}"
                )

        if not missing(row["OrderStatus"]):

            customer_statuses[key][
                str(row["OrderStatus"])
            ] += 1

    matched_orders = sum(order_counts.values())

    customers_with_orders = sum(
        order_counts[key] > 0
        for key in customer_ids
    )

    customers_without_orders = (
        customer_count - customers_with_orders
    )

    repeat_customers = sum(
        order_counts[key] >= 2
        for key in customer_ids
    )

    for key in sorted(customer_ids):

        count = order_counts[key]

        dates = customer_dates[key]

        add_report(
            "customer",

            CustomerID=key,

            Observed_Order_Count=count,

            Has_Observed_Orders=count > 0,

            Has_Multiple_Observed_Orders=count >= 2,

            First_Observed_Order_Date=(
                min(dates).isoformat()
                if dates else ""
            ),

            Last_Observed_Order_Date=(
                max(dates).isoformat()
                if dates else ""
            ),

            Observed_Order_Years=len(
                customer_years[key]
            ),

            Order_Year_Distribution="; ".join(
                f"{year}: {count}"

                for year, count in sorted(
                    customer_years[key].items()
                )
            ),

            Order_Status_Distribution="; ".join(
                f"{status}: {count}"

                for status, count in sorted(
                    customer_statuses[key].items()
                )
            ),

            Share_Of_Matched_Orders_Pct=pct(
                count,
                matched_orders
            ),

            Eligible_Order_Status_Filter_Applied=False,

            Customer_KPI_Validated=False
        )

    check(
        "Customer profile coverage",
        table_counts["Customer"],
        len(reports["customer"])
    )

    check(
        "Sales order customer allocation",
        table_counts["SalesOrder"],
        matched_orders
        + missing_customer
        + unmatched_customer
    )

    check(
        "Customer classification reconciliation",
        customer_count,
        customers_with_orders
        + customers_without_orders
    )

    if missing_customer:

        issue(
            "Review",
            f"{missing_customer} orders have missing customers."
        )

    if unmatched_customer:

        issue(
            "Review",
            f"{unmatched_customer} orders have unmatched customers."
        )


    # ========================================================
    # 17. RELATIONSHIP AND FAN-OUT ASSESSMENT
    # ========================================================

    phase = "Relationship assessment"

    candidates = {}

    for row in declared_relationships:

        parent = row["Parent_Table"]
        child = row["Child_Table"]

        if (
            parent not in SALES_TABLES
            and child not in SALES_TABLES
        ):

            continue

        key = (
            parent,
            row["Parent_Key"],
            child,
            row["Child_Key"]
        )

        candidates[key] = (
            True,
            "Implemented database foreign key"
        )

    scope = list(dict.fromkeys(
        SALES_TABLES + SUPPORTING_TABLES
    ))

    for parent in scope:

        if len(primary_keys[parent]) != 1:
            continue

        parent_key = primary_keys[parent][0]

        for child in scope:

            if child == parent:
                continue

            if (
                parent not in SALES_TABLES
                and child not in SALES_TABLES
            ):

                continue

            child_key = find_column(
                child,
                [parent_key]
            )

            if child_key is None:
                continue

            key = (
                parent,
                parent_key,
                child,
                child_key
            )

            if key not in candidates:

                candidates[key] = (
                    False,
                    "Same-name identifier candidate"
                )

    for key, metadata in sorted(
        candidates.items()
    ):

        parent, parent_key, child, child_key = key

        declared, discovery_method = metadata

        if primary_keys[parent] != [parent_key]:

            issue(
                "Review",
                f"Separate key review required: "
                f"{parent}.{parent_key} -> "
                f"{child}.{child_key}"
            )

            continue

        p = qi(parent)
        c = qi(child)

        pk = qi(parent_key)
        fk = qi(child_key)

        populated = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {c}
            WHERE {fk} IS NOT NULL
              AND TRIM(CAST({fk} AS TEXT)) <> ''
            """
        ).fetchone()[0]

        distinct_keys = connection.execute(
            f"""
            SELECT COUNT(DISTINCT {fk})
            FROM {c}
            WHERE {fk} IS NOT NULL
              AND TRIM(CAST({fk} AS TEXT)) <> ''
            """
        ).fetchone()[0]

        unmatched = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {c} AS c
            LEFT JOIN {p} AS p
              ON c.{fk} = p.{pk}
            WHERE c.{fk} IS NOT NULL
              AND TRIM(CAST(c.{fk} AS TEXT)) <> ''
              AND p.{pk} IS NULL
            """
        ).fetchone()[0]

        matched = populated - unmatched

        fanout = connection.execute(
            f"""
            SELECT
                COUNT(*) AS MatchedParents,

                COALESCE(MAX(ChildCount), 0)
                    AS MaximumChildren,

                COALESCE(
                    SUM(
                        CASE
                            WHEN ChildCount > 1
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS MultipleChildParents

            FROM (

                SELECT
                    p.{pk},
                    COUNT(*) AS ChildCount

                FROM {p} AS p

                INNER JOIN {c} AS c
                    ON p.{pk} = c.{fk}

                WHERE TRIM(
                    CAST(c.{fk} AS TEXT)
                ) <> ''

                GROUP BY p.{pk}
            )
            """
        ).fetchone()

        maximum_children = fanout[
            "MaximumChildren"
        ]

        matched_parents = fanout[
            "MatchedParents"
        ]

        if matched == 0:

            cardinality = "No observed matches"

        elif maximum_children <= 1:

            cardinality = "Observed one-to-one"

        else:

            cardinality = "Observed one-to-many"

        add_report(
            "relationships",

            Parent_Table=parent,
            Parent_Key=parent_key,

            Child_Table=child,
            Child_Key=child_key,

            Discovery_Method=discovery_method,

            Declared_SQL_Foreign_Key=declared,

            Parent_Records=table_counts[parent],

            Child_Records=table_counts[child],

            Populated_Child_Keys=populated,

            Missing_Child_Keys=(
                table_counts[child] - populated
            ),

            Distinct_Populated_Child_Keys=distinct_keys,

            Matched_Child_Records=matched,

            Unmatched_Child_Records=unmatched,

            Match_Percentage=pct(
                matched,
                populated
            ),

            Matched_Parent_Keys=matched_parents,

            Parents_With_Multiple_Children=(
                fanout["MultipleChildParents"]
            ),

            Maximum_Children_Per_Parent=maximum_children,

            Average_Children_Per_Matched_Parent=(
                decimal_text(
                    Decimal(matched)
                    / Decimal(matched_parents)
                )
                if matched_parents else ""
            ),

            Observed_Cardinality=cardinality,

            Potential_Parent_Measure_Duplication=(
                maximum_children > 1
            ),

            Cross_Department_Relationship=(
                (parent in SALES_TABLES)
                != (child in SALES_TABLES)
            ),

            Technical_Join_Compatible=(
                populated > 0
                and unmatched == 0
            ),

            Analytical_Join_Approved=False
        )

        if declared:

            check(
                f"Declared relationship: "
                f"{parent}.{parent_key} -> "
                f"{child}.{child_key}",
                0,
                unmatched
            )


    # ========================================================
    # 18. FINANCIAL REFERENCE ASSESSMENT
    # ========================================================

    phase = "Preliminary financial reconciliation"

    financial_reference = {}

    for row in connection.execute("""
        SELECT
            FiscalYear,
            ObservedReportingPeriods,
            GrossRevenueMinor,
            RevenueDeductionsMinor,
            NetRevenueMinor,
            ProfitBeforeTaxMinor,
            ReportingCurrency,
            ReportingStatus
        FROM vw_fin_annual_income_statement
        ORDER BY FiscalYear
    """):

        year = int(row["FiscalYear"])

        financial_reference[year] = dict(row)

        add_report(
            "financial",

            Reconciliation_Type=(
                "Certified financial reference"
            ),

            Source_Table=(
                "vw_fin_annual_income_statement"
            ),

            Source_Field="NetRevenueMinor",

            Fiscal_Year=year,

            Observed_Reporting_Periods=(
                row["ObservedReportingPeriods"]
            ),

            Gross_Revenue=decimal_text(
                Decimal(row["GrossRevenueMinor"]) / 100
            ),

            Revenue_Deductions=decimal_text(
                Decimal(row["RevenueDeductionsMinor"]) / 100
            ),

            Financial_Net_Revenue=decimal_text(
                Decimal(row["NetRevenueMinor"]) / 100
            ),

            Profit_Before_Tax=decimal_text(
                Decimal(row["ProfitBeforeTaxMinor"]) / 100
            ),

            Reporting_Currency=row["ReportingCurrency"],

            Business_Reconciliation_Approved=False,

            Interpretation=(
                "Technically reconciled provisional "
                "financial reference."
            )
        )

    check(
        "Financial reference years",
        4,
        len(financial_reference)
    )

    reconciliation_tables = {

        "SalesOrder": [
            "OrderDate",
            "SalesOrderDate"
        ],

        "SalesInvoice": [
            "InvoiceDate",
            "SalesInvoiceDate"
        ],

        "SalesReturn": [
            "ReturnDate",
            "SalesReturnDate"
        ],

        "CreditMemo": [
            "CreditMemoDate",
            "MemoDate",
            "IssueDate"
        ],

        "CustomerRefund": [
            "RefundDate",
            "PaymentDate"
        ],

        "ServiceBillingLine": [
            "BillingDate",
            "InvoiceDate",
            "ServiceDate"
        ]
    }

    for table, date_candidates in (
        reconciliation_tables.items()
    ):

        date_column = find_column(
            table,
            date_candidates
        )

        if date_column is None:

            issue(
                "Review",
                f"{table}: reporting date requires mapping."
            )

            continue

        amount_columns = [

            row["Column_Name"]

            for row in reports["monetary"]

            if row["Table_Name"] == table

            and row["Proposed_Measure_Role"]
                == "Monetary value candidate"

            and row["Populated_Records"] > 0
        ]

        if not amount_columns:

            issue(
                "Review",
                f"{table}: monetary measure requires mapping."
            )

        for amount_column in amount_columns:

            annual_totals = defaultdict(
                lambda: Decimal("0")
            )

            annual_counts = Counter()

            excluded = 0

            for row in connection.execute(
                f"""
                SELECT
                    {qi(date_column)},
                    {qi(amount_column)}
                FROM {qi(table)}
                """
            ):

                transaction_date, amount = row

                if (
                    missing(transaction_date)
                    or missing(amount)
                ):

                    excluded += 1
                    continue

                try:

                    parsed = date.fromisoformat(
                        str(transaction_date)[:10]
                    )

                    annual_totals[parsed.year] += (
                        decimal_value(amount)
                    )

                    annual_counts[parsed.year] += 1

                except (
                    ValueError,
                    ArithmeticError,
                    TypeError
                ):

                    excluded += 1

            check(
                f"{table}.{amount_column}: "
                "annual population reconciliation",
                table_counts[table],
                sum(annual_counts.values()) + excluded
            )

            for year in sorted(annual_totals):

                reference = financial_reference.get(year)

                reference_revenue = ""

                if reference:

                    reference_revenue = decimal_text(
                        Decimal(
                            reference["NetRevenueMinor"]
                        ) / 100
                    )

                add_report(
                    "financial",

                    Reconciliation_Type=(
                        "Unapproved commercial amount candidate"
                    ),

                    Source_Table=table,

                    Source_Field=amount_column,

                    Transaction_Date_Field=date_column,

                    Fiscal_Year=year,

                    Candidate_Record_Count=(
                        annual_counts[year]
                    ),

                    Excluded_Records_All_Years=excluded,

                    Exact_Commercial_Candidate_Total=(
                        decimal_text(annual_totals[year])
                    ),

                    Financial_Net_Revenue=reference_revenue,

                    Reporting_Currency="Unconfirmed",

                    Status_Filter_Applied=False,

                    Comparable_To_Recognised_Revenue=False,

                    Business_Reconciliation_Approved=False,

                    Interpretation=(
                        "Diagnostic comparison only; "
                        "revenue recognition and monetary "
                        "semantics remain unapproved."
                    )
                )


    # ========================================================
    # 19. GENERAL LEDGER DOCUMENT ASSESSMENT
    # ========================================================

    phase = "General ledger document assessment"

    ledger_groups = defaultdict(
        lambda: {
            "records": 0,
            "debit": Decimal("0"),
            "credit": Decimal("0")
        }
    )

    for row in connection.execute("""
        SELECT
            SourceDocumentType,
            Debit,
            Credit
        FROM GLEntry
    """):

        document_type = (
            str(row["SourceDocumentType"])
            if row["SourceDocumentType"] is not None
            else ""
        )

        group = ledger_groups[document_type]

        group["records"] += 1

        group["debit"] += decimal_value(
            row["Debit"]
        )

        group["credit"] += decimal_value(
            row["Credit"]
        )

    check(
        "Ledger document profile coverage",
        table_counts["GLEntry"],
        sum(
            group["records"]
            for group in ledger_groups.values()
        )
    )

    check(
        "Ledger debit reconciliation",
        EXPECTED_LEDGER_TOTAL,
        sum(
            group["debit"]
            for group in ledger_groups.values()
        )
    )

    check(
        "Ledger credit reconciliation",
        EXPECTED_LEDGER_TOTAL,
        sum(
            group["credit"]
            for group in ledger_groups.values()
        )
    )

    for document_type, group in sorted(
        ledger_groups.items()
    ):

        add_report(
            "financial",

            Reconciliation_Type=(
                "Ledger source document profile"
            ),

            Source_Table="GLEntry",

            Source_Field="SourceDocumentType",

            Document_Type=document_type,

            Ledger_Record_Count=group["records"],

            Exact_Debit=decimal_text(group["debit"]),

            Exact_Credit=decimal_text(group["credit"]),

            Exact_Net_Debit_Movement=decimal_text(
                group["debit"] - group["credit"]
            ),

            Business_Reconciliation_Approved=False,

            Interpretation=(
                "Document-type ledger activity; "
                "not recognised revenue."
            )
        )

    for table in [

        "SalesOrder",
        "SalesInvoice",
        "SalesReturn",
        "CreditMemo",
        "CustomerRefund",
        "ServiceBillingLine"
    ]:

        if table not in ledger_groups:
            continue

        if len(primary_keys[table]) != 1:
            continue

        parent_key = primary_keys[table][0]

        result = connection.execute(
            f"""
            SELECT
                COUNT(*) AS LedgerRows,

                COUNT(
                    DISTINCT g.SourceDocumentID
                ) AS DistinctDocumentIDs,

                COALESCE(
                    SUM(
                        CASE
                            WHEN s.{qi(parent_key)} IS NULL
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS UnmatchedRows

            FROM GLEntry AS g

            LEFT JOIN {qi(table)} AS s
                ON g.SourceDocumentID
                 = s.{qi(parent_key)}

            WHERE g.SourceDocumentType = ?
            """,
            (table,)
        ).fetchone()

        add_report(
            "financial",

            Reconciliation_Type=(
                "Document-type-scoped identifier test"
            ),

            Source_Table=table,

            Source_Field=parent_key,

            Document_Type=table,

            Ledger_Record_Count=result["LedgerRows"],

            Distinct_Ledger_Document_IDs=(
                result["DistinctDocumentIDs"]
            ),

            Unmatched_Ledger_Rows=result["UnmatchedRows"],

            Matched_Ledger_Rows=(
                result["LedgerRows"]
                - result["UnmatchedRows"]
            ),

            Business_Reconciliation_Approved=False,

            Interpretation=(
                "Identifier coverage only; "
                "posting semantics require review."
            )
        )


    # ========================================================
    # 20. SALES KPI FEASIBILITY
    # ========================================================

    phase = "Sales KPI feasibility"

    for (
        kpi_id,
        name,
        required_tables,
        formula,
        review
    ) in KPI_DEFINITIONS:

        available = [
            table
            for table in required_tables
            if table in schemas
        ]

        candidate_fields = [

            f"{row['Table_Name']}.{row['Column_Name']}"

            for row in reports["attributes"]

            if row["Table_Name"] in required_tables

            and row["Proposed_Analytical_Role"]
                != "Descriptive attribute"
        ]

        add_report(
            "kpis",

            KPI_ID=kpi_id,

            KPI_Name=name,

            Required_Source_Tables="; ".join(
                required_tables
            ),

            Available_Source_Tables="; ".join(
                available
            ),

            All_Required_Tables_Available=(
                set(required_tables) == set(available)
            ),

            Candidate_Field_Count=len(
                candidate_fields
            ),

            Candidate_Fields="; ".join(
                candidate_fields
            ),

            Proposed_Formula=formula,

            Required_Business_Review=review,

            Technical_Feasibility=(
                "Source coverage available; "
                "definition assessment required"
                if set(required_tables) == set(available)
                else "Source coverage incomplete"
            ),

            Formula_Approved=False,

            Analytical_Join_Approved=False,

            KPI_Validated=False,

            KPI_Certified=False
        )

    check(
        "Sales KPI catalogue coverage",
        12,
        len(reports["kpis"])
    )

    check(
        "Sales KPI source table coverage",
        12,
        sum(
            row["All_Required_Tables_Available"]
            for row in reports["kpis"]
        )
    )


    # ========================================================
    # 21. BUSINESS REVIEW REQUIREMENTS
    # ========================================================

    phase = "Business review requirements"

    review_requirements = [

        "Sales orders, invoices and recognised revenue "
        "are distinct measures.",

        "Header and line monetary amounts must not be "
        "combined without reconciliation.",

        "Transaction status eligibility requires "
        "business definition.",

        "Customer activity includes all observed matched "
        "orders without approved status filters.",

        "Customer retention requires comparable periods "
        "and approved customer cohorts.",

        "Discount rates, amounts and unit prices require "
        "separate aggregation treatment.",

        "Returns, credit memos and refunds may represent "
        "overlapping commercial events.",

        "Partial shipments and cancelled quantities "
        "require fulfilment treatment.",

        "Service billing may overlap with invoice revenue.",

        "Commission accruals, adjustments and payments "
        "represent different transaction stages.",

        "Observed reporting periods do not establish "
        "complete fiscal years.",

        "Financial reporting currency remains unconfirmed.",

        "Same-name identifier matches do not establish "
        "approved analytical joins.",

        "Monetary scaling compatibility does not establish "
        "a formal rounding policy.",

        "Customer order concentration is not equivalent "
        "to customer revenue concentration.",

        "The causes of the 2026 profitability decline "
        "have not yet been established."
    ]

    for message in review_requirements:

        issue("Review", message)


    # ========================================================
    # 22. FINAL TECHNICAL VALIDATION
    # ========================================================

    phase = "Final technical controls"

    check(
        "Sales table assessment completeness",
        EXPECTED_SALES_TABLES,
        len(reports["tables"])
    )

    check(
        "Sales attribute assessment completeness",
        EXPECTED_SALES_COLUMNS,
        len(reports["attributes"])
    )

    check(
        "Sales transaction grain coverage",
        EXPECTED_SALES_TABLES,
        len(reports["grain"])
    )

    check(
        "Sales source record reconciliation",
        EXPECTED_SALES_RECORDS,
        sum(
            row["Record_Count"]
            for row in reports["tables"]
        )
    )

    check(
        "Sales source column reconciliation",
        EXPECTED_SALES_COLUMNS,
        sum(
            row["Column_Count"]
            for row in reports["tables"]
        )
    )

    check(
        "Sales missing-cell reconciliation",
        sum(
            row["Missing_Cells"]
            for row in reports["tables"]
        ),
        sum(
            row["Missing_Records"]
            for row in reports["attributes"]
        )
    )

    check(
        "Numeric parse failures",
        0,
        numeric_failures
    )

    check(
        "Temporal parse failures",
        0,
        temporal_failures
    )

    check(
        "Valid sales primary keys",
        EXPECTED_SALES_TABLES,
        sum(
            row["Primary_Key_Valid"]
            for row in reports["tables"]
        )
    )

    check(
        "Production database changes",
        0,
        connection.total_changes
    )

    check(
        "Sales KPI certifications issued",
        0,
        sum(
            row["KPI_Certified"]
            for row in reports["kpis"]
        )
    )

    execution_completed = True

    log("Sales technical assessment completed.")


# ============================================================
# 23. ERROR HANDLING
# ============================================================

except BaseException as error:

    execution_completed = False

    issue(
        "Critical",
        f"{type(error).__name__}: {error}"
    )

    log(traceback.format_exc())


# ============================================================
# 24. DATABASE PROTECTION
# ============================================================

finally:

    phase = "Final database protection"

    if connection is not None:

        try:

            connection.rollback()
            connection.close()

            log("Read-only database connection closed.")

        except Exception as error:

            execution_completed = False

            issue(
                "Critical",
                f"Database closure failed: {error}"
            )

    try:

        if DATABASE.is_file():

            database_hash_after = sha256_file(
                DATABASE
            )

        check(
            "Production database checksum unchanged",
            True,
            (
                database_hash_before is not None
                and database_hash_before
                    == database_hash_after
                    == certified_hash
            ),
            fatal=False
        )

        check(
            "Final database sidecars absent",
            [],
            sidecars(DATABASE),
            fatal=False
        )

    except Exception as error:

        execution_completed = False

        issue(
            "Critical",
            f"Final database verification failed: {error}"
        )


# ============================================================
# 25. GENERATE VALIDATION FILES 147–158
# ============================================================

phase = "Validation report generation"

REPORT_FIELDS = {

    "tables": [
        "Run_ID",
        "Table_Name",
        "Record_Count",
        "Column_Count"
    ],

    "attributes": [
        "Run_ID",
        "Table_Name",
        "Column_Name",
        "Validated_Source_Type"
    ],

    "grain": [
        "Run_ID",
        "Table_Name",
        "Proposed_Grain",
        "Primary_Key"
    ],

    "status": [
        "Run_ID",
        "Table_Name",
        "Column_Name",
        "Observed_Value",
        "Record_Count"
    ],

    "temporal": [
        "Run_ID",
        "Table_Name",
        "Column_Name",
        "Earliest_Date",
        "Latest_Date"
    ],

    "monetary": [
        "Run_ID",
        "Table_Name",
        "Column_Name",
        "Proposed_Measure_Role",
        "Exact_Diagnostic_Total"
    ],

    "customer": [
        "Run_ID",
        "CustomerID",
        "Observed_Order_Count"
    ],

    "relationships": [
        "Run_ID",
        "Parent_Table",
        "Parent_Key",
        "Child_Table",
        "Child_Key"
    ],

    "financial": [
        "Run_ID",
        "Reconciliation_Type",
        "Source_Table",
        "Source_Field"
    ],

    "kpis": [
        "Run_ID",
        "KPI_ID",
        "KPI_Name",
        "Technical_Feasibility"
    ],

    "controls": [
        "Run_ID",
        "Phase",
        "Validation_Control",
        "Expected_Result",
        "Actual_Result",
        "Passed"
    ],

    "exceptions": [
        "Run_ID",
        "Phase",
        "Priority",
        "Issue"
    ]
}

try:

    for key, fields in REPORT_FIELDS.items():

        write_report(key, fields)

    reports_generated = all(
        OUTPUTS[key].is_file()
        for key in REPORT_FIELDS
    )

except BaseException as error:

    reports_generated = False

    issue(
        "Critical",
        f"Report generation failed: {error}"
    )

    log(traceback.format_exc())


# ============================================================
# 26. FINAL STATUS CALCULATIONS
# ============================================================

database_unchanged = (

    database_hash_before is not None

    and database_hash_before
        == database_hash_after
        == certified_hash
)

passed_controls = sum(
    row["Passed"]
    for row in reports["controls"]
)

failed_controls = (
    len(reports["controls"]) - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"
    for row in reports["exceptions"]
)

review_exceptions = sum(
    row["Priority"] == "Review"
    for row in reports["exceptions"]
)

success_rate = (

    passed_controls
    / len(reports["controls"])
    * 100

    if reports["controls"] else 0
)

monetary_candidates = [

    row

    for row in reports["monetary"]

    if row["Potential_Monetary_Field"]
]

minor_compatible = [

    row

    for row in monetary_candidates

    if row["Integer_Aggregation_Range_Safe"]
]

real_difference_cases = sum(

    row["SQLite_REAL_Difference"] != ""

    and Decimal(
        row["SQLite_REAL_Difference"]
    ) != 0

    for row in reports["monetary"]
)

assessment_passed = (

    execution_completed

    and reports_generated

    and database_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and len(reports["tables"])
        == EXPECTED_SALES_TABLES

    and len(reports["attributes"])
        == EXPECTED_SALES_COLUMNS

    and len(reports["kpis"]) == 12
)

elapsed = (
    datetime.now() - START_TIME
).total_seconds()


# ============================================================
# 27. FINAL EXECUTIVE SUMMARY
# ============================================================

summary = [

    "=" * 70,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "SALES AND CUSTOMER DATA STRUCTURE ASSESSMENT",

    "STAGE 4.7.3.1",

    "=" * 70,

    f"Run ID: {RUN_ID}",

    "",

    "PRODUCTION DATABASE PROTECTION",

    "-" * 70,

    f"Database checksum before: {database_hash_before}",

    f"Database checksum after: {database_hash_after}",

    f"Production database unchanged: {database_unchanged}",

    "",

    "SALES BUSINESS PROCESS COVERAGE",

    "-" * 70
]

for group, tables in SALES_GROUPS.items():

    records = sum(
        table_counts.get(table, 0)
        for table in tables
    )

    summary.append(
        f"{group}: "
        f"{len(tables)} tables; "
        f"{records:,} records"
    )

summary.extend([

    "",

    "SALES DATA STRUCTURE",

    "-" * 70,

    f"Sales tables assessed: {len(reports['tables'])}",

    f"Sales source records: {sales_records:,}",

    f"Sales source columns: {sales_columns:,}",

    f"Sales missing cells: "
    f"{sum(r['Missing_Cells'] for r in reports['tables']):,}",

    f"Entirely empty sales columns: "
    f"{sum(r['Entirely_Empty_Columns'] for r in reports['tables'])}",

    f"Valid sales primary keys: "
    f"{sum(r['Primary_Key_Valid'] for r in reports['tables'])}",

    f"Transaction grain definitions proposed: "
    f"{len(reports['grain'])}",

    "Business transaction grains approved: 0",

    "",

    "STATUS AND TEMPORAL ASSESSMENT",

    "-" * 70,

    f"Categorical value profiles: {len(reports['status'])}",

    f"Temporal attributes assessed: {len(reports['temporal'])}",

    f"Temporal parse failures: {temporal_failures}",

    "",

    "NUMERIC AND MONETARY ASSESSMENT",

    "-" * 70,

    f"Numeric attributes assessed: {len(reports['monetary'])}",

    f"Potential monetary attributes: {len(monetary_candidates)}",

    f"Potential monetary attributes compatible "
    f"with two-decimal integer scaling: "
    f"{len(minor_compatible)}",

    f"Numeric parse failures: {numeric_failures}",

    f"SQLite REAL nonzero diagnostic differences: "
    f"{real_difference_cases}",

    "Financial reporting currency confirmed: False",

    "Commercial monetary aggregations approved: 0",

    "",

    "CUSTOMER ACTIVITY PROFILE",

    "-" * 70,

    f"Customer master records: {customer_count:,}",

    f"Customers with observed orders: "
    f"{customers_with_orders:,}",

    f"Customers without observed orders: "
    f"{customers_without_orders:,}",

    f"Customers with multiple observed orders: "
    f"{repeat_customers:,}",

    f"Orders linked to customer master: "
    f"{matched_orders:,}",

    f"Observed customer participation percentage: "
    f"{pct(customers_with_orders, customer_count)}",

    f"Observed multiple-order customer percentage: "
    f"{pct(repeat_customers, customers_with_orders)}",

    "Approved order status filters applied: False",

    "Customer activity measures are diagnostic only.",

    "",

    "RELATIONSHIP ASSESSMENT",

    "-" * 70,

    f"Relationship candidates assessed: "
    f"{len(reports['relationships'])}",

    f"Declared sales-related foreign keys assessed: "
    f"{sum(r['Declared_SQL_Foreign_Key'] for r in reports['relationships'])}",

    f"Technically compatible relationships: "
    f"{sum(r['Technical_Join_Compatible'] for r in reports['relationships'])}",

    f"Cross-department relationship candidates: "
    f"{sum(r['Cross_Department_Relationship'] for r in reports['relationships'])}",

    f"Potential parent measure duplication risks: "
    f"{sum(r['Potential_Parent_Measure_Duplication'] for r in reports['relationships'])}",

    "Analytical joins approved: 0",

    "",

    "SALES AND FINANCIAL INTEGRATION",

    "-" * 70,

    f"Financial reconciliation assessment records: "
    f"{len(reports['financial'])}",

    "Sales-to-financial business reconciliation approved: False",

    "",

    "SALES KPI FEASIBILITY",

    "-" * 70,

    f"Proposed sales KPIs assessed: "
    f"{len(reports['kpis'])}",

    f"KPIs with required source tables available: "
    f"{sum(r['All_Required_Tables_Available'] for r in reports['kpis'])}",

    "Sales KPI formulas approved: 0",

    "Sales KPIs validated: 0",

    "Sales KPIs certified: 0",

    "",

    "=" * 70,

    "FINAL SALES DATA ASSESSMENT STATUS",

    "=" * 70,

    f"Validation controls assessed: "
    f"{len(reports['controls'])}",

    f"Validation controls passed: {passed_controls}",

    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",

    f"Review exceptions: {review_exceptions}",

    f"Production database unchanged: {database_unchanged}",

    f"Validation execution completed: {execution_completed}",

    f"Validation reports generated: {reports_generated}",

    f"Production database modified: "
    f"{not database_unchanged if database_hash_before else 'Unknown'}",

    "Sales analytical views created: 0",

    f"Sales technical assessment passed: {assessment_passed}",

    f"Ready for Stage 4.7.3.2: {assessment_passed}",

    "Assessment scope: Technical profiling and "
    "preliminary analytical feasibility",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: {datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)


# ============================================================
# 28. PUBLISH FINAL RESULTS
# ============================================================

try:

    write_report(
        "exceptions",
        REPORT_FIELDS["exceptions"]
    )

    write_text(
        OUTPUTS["summary"],
        summary_text
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        f"Summary saved: {OUTPUTS['summary'].name}"
    )

    log(
        f"Sales technical assessment passed: "
        f"{assessment_passed}"
    )

    log("=" * 70)

except BaseException as error:

    assessment_passed = False

    print(
        f"Final output publication failed: {error}",
        flush=True
    )


# ============================================================
# 29. EXECUTION EXIT STATUS
# ============================================================

if not assessment_passed:

    raise SystemExit(1)

raise SystemExit(0)