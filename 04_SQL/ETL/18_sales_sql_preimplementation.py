"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.3.3.1
Sales SQL Preimplementation Assessment

Script: 18_sales_sql_preimplementation.py
Version: 1.0

Database access: READ ONLY
Dependencies: Python standard library

Outputs: Validation files 178-193

Purpose:
    Establish monetary precision, analytical grain,
    safe joins, transaction eligibility, financial
    integration and proposed SQL view architecture.

No SQL views are created by this script.
============================================================
"""

import csv
import hashlib
import os
import re
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, getcontext, ROUND_HALF_UP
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

ZERO = Decimal("0")
CENT = Decimal("0.01")
HUNDRED = Decimal("100")

SQLITE_INTEGER_MAX = 9223372036854775807
SQLITE_INTEGER_MIN = -9223372036854775808

EXPECTED_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_SALES_TABLES = 25
EXPECTED_SALES_RECORDS = 180546
EXPECTED_SALES_COLUMNS = 288

EXPECTED_ENTERPRISE_TABLES = 82
EXPECTED_ENTERPRISE_RECORDS = 2270230
EXPECTED_ENTERPRISE_COLUMNS = 922
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_LEDGER_RECORDS = 815921
EXPECTED_LEDGER_TOTAL = Decimal("731949908.31")

EXPECTED_FINANCIAL_VIEWS = {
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
# 2. OUTPUT CONFIGURATION
# ============================================================

OUTPUT_NAMES = {

    "grain":
        "178_sales_analytical_grain_register.csv",

    "precision":
        "179_sales_monetary_precision_assessment.csv",

    "aggregation":
        "180_sales_integer_aggregation_validation.csv",

    "relationships":
        "181_sales_analytical_join_validation.csv",

    "fanout":
        "182_sales_join_fanout_assessment.csv",

    "statuses":
        "183_sales_transaction_eligibility_register.csv",

    "pricing":
        "184_sales_pricing_exception_assessment.csv",

    "fulfilment":
        "185_sales_fulfilment_scope_assessment.csv",

    "commission":
        "186_sales_commission_allocation_assessment.csv",

    "financial":
        "187_sales_financial_posting_reconciliation.csv",

    "views":
        "188_proposed_sales_sql_view_register.csv",

    "kpis":
        "189_sales_kpi_implementation_readiness.csv",

    "controls":
        "190_sales_preimplementation_controls.csv",

    "exceptions":
        "191_sales_preimplementation_exceptions.csv",

    "summary":
        "192_sales_sql_preimplementation_summary.txt",

    "log":
        "193_sales_sql_preimplementation_execution.log"
}

OUTPUTS = {
    key: VALIDATION / filename
    for key, filename in OUTPUT_NAMES.items()
}

reports = {
    key: []
    for key in OUTPUTS
    if key not in {"summary", "log"}
}

connection = None

data = {}
schemas = {}
primary_keys = {}

statistics = {}

phase = "Initialisation"

database_hash_before = None
database_hash_after = None

execution_completed = False
reports_generated = False


# ============================================================
# 3. SUPPORT FUNCTIONS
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


def add_report(key, **values):

    reports[key].append({
        "Run_ID": RUN_ID,
        **values
    })


def issue(priority, area, message):

    add_report(
        "exceptions",

        Phase=phase,
        Priority=priority,
        Area=area,
        Issue=str(message),

        Business_Review_Required=(
            priority == "Review"
        )
    )

    log(
        f"{priority.upper()}: "
        f"{area}: {message}"
    )


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    add_report(
        "controls",

        Phase=phase,

        Validation_Control=name,

        Expected_Result=str(expected),

        Actual_Result=str(actual),

        Passed=passed
    )

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"Expected {expected}; "
            f"received {actual}"
        )

        issue("Critical", name, message)

        if fatal:

            raise RuntimeError(
                f"{name}: {message}"
            )

    return passed


def qi(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )


def missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def dec(value):

    if missing(value):

        raise ValueError(
            "Missing numeric value"
        )

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite value: {value}"
        )

    return result


def text(value):

    if value is None:

        return ""

    if isinstance(value, Decimal):

        return format(value, "f")

    return str(value)


def percentage(numerator, denominator):

    if denominator == 0:

        return ""

    return text(
        (
            Decimal(numerator)
            / Decimal(denominator)
            * HUNDRED
        ).quantize(
            Decimal("0.000001"),
            rounding=ROUND_HALF_UP
        )
    )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(
                8 * 1024 * 1024
            ),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def sidecars():

    return [

        str(Path(str(DATABASE) + suffix))

        for suffix in [
            "-journal",
            "-wal",
            "-shm"
        ]

        if Path(
            str(DATABASE) + suffix
        ).exists()
    ]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(
            csv.DictReader(file)
        )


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

    fields = list(default_fields)

    for row in reports[key]:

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
        writer.writerows(reports[key])

    os.replace(temporary, path)

    log(
        f"Report saved: {path.name}"
    )


def certification_value(content, label):

    values = re.findall(

        r"^" + re.escape(label)
        + r":[ \t]*(.*?)[ \t]*$",

        content,

        flags=re.MULTILINE
    )

    values = [
        value.strip()
        for value in values
    ]

    if not values:

        raise RuntimeError(
            f"Certification field missing: {label}"
        )

    if len(set(values)) != 1:

        raise RuntimeError(
            f"Conflicting certification field: {label}"
        )

    return values[-1]


def index_rows(table, key):

    result = {}

    for row in data[table]:

        value = row[key]

        if missing(value):

            raise RuntimeError(
                f"Missing key: {table}.{key}"
            )

        if value in result:

            raise RuntimeError(
                f"Duplicate key: {table}.{key}"
            )

        result[value] = row

    return result


def group_rows(table, key):

    result = defaultdict(list)

    for row in data[table]:

        if not missing(row[key]):

            result[row[key]].append(row)

    return result


def sum_field(rows, field):

    total = ZERO
    populated = 0
    absent = 0

    for row in rows:

        value = row[field]

        if missing(value):

            absent += 1

        else:

            total += dec(value)
            populated += 1

    return total, populated, absent


def integer_scale(value, scale):

    number = dec(value)

    multiplier = Decimal(10) ** scale

    scaled = number * multiplier

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Value cannot be represented "
            f"exactly at scale {scale}: {value}"
        )

    integer = int(scaled)

    if not (
        SQLITE_INTEGER_MIN
        <= integer
        <= SQLITE_INTEGER_MAX
    ):

        raise OverflowError(
            f"SQLite integer overflow: {value}"
        )

    return integer


def decimal_places(value):

    number = dec(value)

    if number == ZERO:

        return 0

    return max(
        0,
        -number.normalize().as_tuple().exponent
    )


def require_fields(table, fields):

    check(

        f"{table}: required source fields",

        set(fields),

        set(fields) & schemas[table]
    )


# ============================================================
# 4. ANALYTICAL GRAIN DEFINITIONS
# ============================================================

GRAIN_DEFINITIONS = {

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
        "One customer refund transaction",

    "ServiceEngagement":
        "One service engagement",

    "ServiceEngagementAssignment":
        "One service engagement assignment",

    "ServiceTimeEntry":
        "One service time entry",

    "ServiceBillingLine":
        "One service billing line",

    "PromotionProgram":
        "One promotion programme",

    "PriceList":
        "One price list header",

    "PriceListLine":
        "One price list line",

    "PriceOverrideApproval":
        "One price override approval record",

    "SalesCommissionAccrual":
        "One commission accrual",

    "SalesCommissionAdjustment":
        "One commission adjustment",

    "SalesCommissionPayment":
        "One commission payment header",

    "SalesCommissionPaymentLine":
        "One commission payment allocation",

    "SalesCommissionRate":
        "One commission rate record"
}


# ============================================================
# 5. MONETARY AND NUMERIC MEASURE CONFIGURATION
# ============================================================

MONETARY_FIELDS = {

    "Customer": [
        "CreditLimit"
    ],

    "SalesOrder": [
        "OrderTotal"
    ],

    "SalesOrderLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "SalesInvoice": [
        "SubTotal",
        "FreightAmount",
        "TaxAmount",
        "GrandTotal"
    ],

    "SalesInvoiceLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "Shipment": [
        "FreightCost",
        "BillableFreightAmount"
    ],

    "ShipmentLine": [
        "ExtendedStandardCost"
    ],

    "SalesReturnLine": [
        "ExtendedStandardCost"
    ],

    "CreditMemo": [
        "SubTotal",
        "FreightCreditAmount",
        "TaxAmount",
        "GrandTotal"
    ],

    "CreditMemoLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "CustomerRefund": [
        "Amount"
    ],

    "ServiceEngagement": [
        "HourlyRate"
    ],

    "ServiceTimeEntry": [
        "CostRateUsed",
        "ExtendedCost"
    ],

    "ServiceBillingLine": [
        "HourlyRate",
        "LineAmount"
    ],

    "PriceListLine": [
        "UnitPrice",
        "MinimumUnitPrice"
    ],

    "PriceOverrideApproval": [
        "ReferenceUnitPrice",
        "RequestedUnitPrice",
        "ApprovedUnitPrice"
    ],

    "SalesCommissionAccrual": [
        "CommissionBaseAmount",
        "CommissionAmount"
    ],

    "SalesCommissionAdjustment": [
        "CommissionBaseReductionAmount",
        "CommissionAdjustmentAmount"
    ],

    "SalesCommissionPayment": [
        "GrossAccrualAmount",
        "AdjustmentAmount",
        "NetPaymentAmount"
    ],

    "SalesCommissionPaymentLine": [
        "Amount"
    ]
}

NONADDITIVE_FIELDS = {

    "CreditLimit",
    "BaseListPrice",
    "UnitPrice",
    "HourlyRate",
    "CostRateUsed",
    "MinimumUnitPrice",
    "ReferenceUnitPrice",
    "RequestedUnitPrice",
    "ApprovedUnitPrice"
}


# ============================================================
# 6. RELATIONSHIP CONFIGURATION
# ============================================================

RELATIONSHIP_SPECS = [

    (
        "Customer", "CustomerID",
        "SalesOrder", "CustomerID"
    ),

    (
        "Customer", "CustomerID",
        "SalesInvoice", "CustomerID"
    ),

    (
        "SalesOrder", "SalesOrderID",
        "SalesOrderLine", "SalesOrderID"
    ),

    (
        "SalesOrder", "SalesOrderID",
        "SalesInvoice", "SalesOrderID"
    ),

    (
        "SalesInvoice", "SalesInvoiceID",
        "SalesInvoiceLine", "SalesInvoiceID"
    ),

    (
        "SalesOrderLine", "SalesOrderLineID",
        "SalesInvoiceLine", "SalesOrderLineID"
    ),

    (
        "SalesOrder", "SalesOrderID",
        "Shipment", "SalesOrderID"
    ),

    (
        "Shipment", "ShipmentID",
        "ShipmentLine", "ShipmentID"
    ),

    (
        "SalesOrderLine", "SalesOrderLineID",
        "ShipmentLine", "SalesOrderLineID"
    ),

    (
        "ShipmentLine", "ShipmentLineID",
        "SalesInvoiceLine", "ShipmentLineID"
    ),

    (
        "SalesReturn", "SalesReturnID",
        "SalesReturnLine", "SalesReturnID"
    ),

    (
        "ShipmentLine", "ShipmentLineID",
        "SalesReturnLine", "ShipmentLineID"
    ),

    (
        "SalesInvoice", "SalesInvoiceID",
        "CreditMemo", "OriginalSalesInvoiceID"
    ),

    (
        "CreditMemo", "CreditMemoID",
        "CreditMemoLine", "CreditMemoID"
    ),

    (
        "SalesReturnLine", "SalesReturnLineID",
        "CreditMemoLine", "SalesReturnLineID"
    ),

    (
        "CreditMemo", "CreditMemoID",
        "CustomerRefund", "CreditMemoID"
    ),

    (
        "ServiceEngagement", "ServiceEngagementID",
        "ServiceTimeEntry", "ServiceEngagementID"
    ),

    (
        "ServiceEngagement", "ServiceEngagementID",
        "ServiceBillingLine", "ServiceEngagementID"
    ),

    (
        "SalesInvoiceLine", "SalesInvoiceLineID",
        "ServiceBillingLine", "SalesInvoiceLineID"
    ),

    (
        "SalesCommissionAccrual",
        "SalesCommissionAccrualID",
        "SalesCommissionAdjustment",
        "SalesCommissionAccrualID"
    ),

    (
        "SalesCommissionPayment",
        "SalesCommissionPaymentID",
        "SalesCommissionPaymentLine",
        "SalesCommissionPaymentID"
    ),

    (
        "SalesCommissionRate",
        "SalesCommissionRateID",
        "SalesCommissionAccrual",
        "SalesCommissionRateID"
    )
]


# ============================================================
# 7. MAIN EXECUTION
# ============================================================

try:

    OUTPUTS["log"].write_text(
        "",
        encoding="utf-8"
    )

    log("=" * 70)
    log("SALES SQL PREIMPLEMENTATION ASSESSMENT")
    log(f"Run ID: {RUN_ID}")
    log("=" * 70)

    write_text(

        OUTPUTS["summary"],

        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # ========================================================
    # 8. PREREQUISITE VALIDATION
    # ========================================================

    phase = "Prerequisite validation"

    required_files = [

        DATABASE,

        VALIDATION
        / "148_sales_attribute_assessment.csv",

        VALIDATION
        / "164_sales_discount_formula_assessment.csv",

        VALIDATION
        / "173_sales_kpi_definition_register.csv",

        VALIDATION
        / "174_sales_metric_validation_controls.csv",

        VALIDATION
        / "176_sales_metric_definition_summary.txt",

        VALIDATION
        / "06_sqlite_column_type_mapping.csv"
    ]

    for path in required_files:

        check(

            f"Required file exists: {path.name}",

            True,

            path.is_file()
        )

    previous_summary = (

        VALIDATION
        / "176_sales_metric_definition_summary.txt"

    ).read_text(
        encoding="utf-8-sig"
    )

    required_certifications = {

        "Sales metric definition assessment passed":
            "True",

        "Ready for sales SQL preimplementation assessment":
            "True",

        "Production database unchanged":
            "True",

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0",

        "Validation execution completed":
            "True",

        "Validation reports generated":
            "True"
    }

    for label, expected in (
        required_certifications.items()
    ):

        check(

            f"Previous certification: {label}",

            expected,

            certification_value(
                previous_summary,
                label
            )
        )

    previous_controls = read_csv(

        VALIDATION
        / "174_sales_metric_validation_controls.csv"
    )

    check(

        "Previous control count",

        int(
            certification_value(
                previous_summary,
                "Validation controls assessed"
            )
        ),

        len(previous_controls)
    )

    check(

        "Previous failed controls",

        0,

        sum(

            str(row["Passed"]).lower()
            != "true"

            for row in previous_controls
        )
    )

    previous_run_id = certification_value(
        previous_summary,
        "Run ID"
    )

    check(

        "Previous control run consistency",

        {previous_run_id},

        {
            row["Run_ID"]
            for row in previous_controls
        }
    )

    check(

        "Previous certified database checksum",

        EXPECTED_HASH,

        certification_value(

            previous_summary,

            "Database checksum after"

        ).upper()
    )

    check(

        "Database sidecars absent",

        [],

        sidecars()
    )

    database_hash_before = sha256_file(
        DATABASE
    )

    check(

        "Production database checksum",

        EXPECTED_HASH,

        database_hash_before
    )


    # ========================================================
    # 9. READ-ONLY DATABASE CONNECTION
    # ========================================================

    phase = "Database integrity"

    connection = sqlite3.connect(

        DATABASE.resolve().as_uri()
        + "?mode=ro",

        uri=True,

        timeout=120
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute("BEGIN")

    check(

        "Read-only database protection",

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

    enterprise_tables = [

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
              AND name NOT GLOB 'audit_*'
        """)
    ]

    check(

        "Enterprise business tables",

        EXPECTED_ENTERPRISE_TABLES,

        len(enterprise_tables)
    )

    enterprise_records = 0
    enterprise_columns = 0
    enterprise_foreign_keys = 0

    declared_relationships = set()

    for table in enterprise_tables:

        enterprise_records += (

            connection.execute(

                f"SELECT COUNT(*) "
                f"FROM {qi(table)}"

            ).fetchone()[0]
        )

        enterprise_columns += len(

            connection.execute(

                f"PRAGMA table_info({qi(table)})"

            ).fetchall()
        )

        foreign_keys = connection.execute(

            f"PRAGMA foreign_key_list({qi(table)})"

        ).fetchall()

        enterprise_foreign_keys += len(
            foreign_keys
        )

        for row in foreign_keys:

            declared_relationships.add((

                row["table"],

                row["to"],

                table,

                row["from"]
            ))

    check(

        "Enterprise record count",

        EXPECTED_ENTERPRISE_RECORDS,

        enterprise_records
    )

    check(

        "Enterprise attribute count",

        EXPECTED_ENTERPRISE_COLUMNS,

        enterprise_columns
    )

    check(

        "Enterprise foreign-key count",

        EXPECTED_FOREIGN_KEYS,

        enterprise_foreign_keys
    )

    existing_views = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    check(

        "Existing financial views preserved",

        EXPECTED_FINANCIAL_VIEWS,

        existing_views
    )


    # ========================================================
    # 10. SALES SOURCE SCHEMA
    # ========================================================

    phase = "Sales source schema"

    attribute_profile = read_csv(

        VALIDATION
        / "148_sales_attribute_assessment.csv"
    )

    expected_schema = defaultdict(set)

    for row in attribute_profile:

        expected_schema[
            row["Table_Name"]
        ].add(
            row["Column_Name"]
        )

    check(

        "Sales attribute profile count",

        EXPECTED_SALES_COLUMNS,

        len(attribute_profile)
    )

    check(

        "Sales table scope",

        set(GRAIN_DEFINITIONS),

        set(expected_schema)
    )

    for table in GRAIN_DEFINITIONS:

        table_info = connection.execute(

            f"PRAGMA table_info({qi(table)})"

        ).fetchall()

        schemas[table] = {

            row["name"]

            for row in table_info
        }

        check(

            f"{table}: schema preserved",

            expected_schema[table],

            schemas[table]
        )

        keys = [

            row["name"]

            for row in table_info

            if row["pk"] > 0
        ]

        check(

            f"{table}: single primary key",

            1,

            len(keys)
        )

        primary_keys[table] = keys[0]

        data[table] = [

            dict(row)

            for row in connection.execute(

                f"SELECT * FROM {qi(table)}"
            )
        ]

        log(

            f"Loaded {table}: "

            f"{len(data[table]):,} records"
        )

    check(

        "Sales tables loaded",

        EXPECTED_SALES_TABLES,

        len(data)
    )

    check(

        "Sales records loaded",

        EXPECTED_SALES_RECORDS,

        sum(
            len(rows)
            for rows in data.values()
        )
    )

    check(

        "Sales attributes loaded",

        EXPECTED_SALES_COLUMNS,

        sum(
            len(columns)
            for columns in schemas.values()
        )
    )


    # ========================================================
    # 11. ANALYTICAL GRAIN ASSESSMENT
    # ========================================================

    phase = "Analytical grain assessment"

    for table, grain in (
        GRAIN_DEFINITIONS.items()
    ):

        key = primary_keys[table]

        values = [

            row[key]

            for row in data[table]
        ]

        missing_keys = sum(

            missing(value)

            for value in values
        )

        distinct_keys = len({

            value

            for value in values

            if not missing(value)
        })

        duplicate_keys = (

            len(values)

            - missing_keys

            - distinct_keys
        )

        check(

            f"{table}: missing primary keys",

            0,

            missing_keys
        )

        check(

            f"{table}: duplicate primary keys",

            0,

            duplicate_keys
        )

        add_report(

            "grain",

            Table_Name=table,

            Primary_Key=key,

            Proposed_Analytical_Grain=grain,

            Source_Record_Count=len(values),

            Distinct_Primary_Keys=distinct_keys,

            Missing_Primary_Keys=missing_keys,

            Duplicate_Primary_Keys=duplicate_keys,

            Technical_Grain_Validated=True,

            Business_Grain_Approved=False
        )


    # ========================================================
    # 12. MONETARY PRECISION ASSESSMENT
    # ========================================================

    phase = "Monetary precision assessment"

    type_mapping = read_csv(

        VALIDATION
        / "06_sqlite_column_type_mapping.csv"
    )

    source_types = {

        (
            row["Table_Name"],
            row["Column_Name"]
        ):

        row["Validated_Source_Type"]

        for row in type_mapping
    }

    precision_compatible_fields = 0
    precision_review_fields = 0

    aggregation_compatible_fields = 0

    total_numeric_values = 0

    for table, fields in (
        MONETARY_FIELDS.items()
    ):

        require_fields(table, fields)

        for field in fields:

            values = [

                row[field]

                for row in data[table]

                if not missing(row[field])
            ]

            total_numeric_values += len(values)

            observed_scale = max(

                (
                    decimal_places(value)

                    for value in values
                ),

                default=0
            )

            source_type = source_types.get(

                (table, field),

                "Unknown"
            )

            declared_scale_match = re.search(

                r"DECIMAL\s*\(\s*\d+\s*,\s*(\d+)\s*\)",

                str(source_type),

                flags=re.IGNORECASE
            )

            declared_scale = (

                int(
                    declared_scale_match.group(1)
                )

                if declared_scale_match

                else None
            )

            proposed_scale = max(

                2,

                observed_scale,

                declared_scale
                if declared_scale is not None
                else 0
            )

            exact_total = ZERO

            integer_total = 0

            absolute_integer_total = 0

            negative_count = 0
            zero_count = 0

            roundtrip_failures = 0
            integer_failures = 0

            max_absolute_integer = 0

            for value in values:

                number = dec(value)

                exact_total += number

                negative_count += int(
                    number < ZERO
                )

                zero_count += int(
                    number == ZERO
                )

                try:

                    integer = integer_scale(

                        value,

                        proposed_scale
                    )

                except (
                    ValueError,
                    OverflowError
                ):

                    integer_failures += 1
                    continue

                integer_total += integer

                absolute_integer_total += abs(
                    integer
                )

                max_absolute_integer = max(

                    max_absolute_integer,

                    abs(integer)
                )

                reconstructed = (

                    Decimal(integer)

                    / (
                        Decimal(10)
                        ** proposed_scale
                    )
                )

                roundtrip_failures += int(

                    reconstructed != number
                )

            sqlite_conversion_failures = 0
            sqlite_conversion_tested = 0

            sqlite_conversion_error = ""

            multiplier = 10 ** proposed_scale

            # Test the proposed SQLite conversion against
            # independently calculated exact Decimal values.

            if (

                values

                and integer_failures == 0

                and multiplier <= SQLITE_INTEGER_MAX
            ):

                try:

                    query = f"""
                        SELECT
                            {qi(field)} AS OriginalValue,

                            CAST(
                                ROUND(
                                    CAST(
                                        {qi(field)} AS REAL
                                    ) * ?,
                                    0
                                ) AS INTEGER
                            ) AS ConvertedInteger

                        FROM {qi(table)}

                        WHERE {qi(field)} IS NOT NULL
                          AND TRIM(
                              CAST({qi(field)} AS TEXT)
                          ) <> ''
                    """

                    for row in connection.execute(

                        query,

                        (multiplier,)
                    ):

                        if missing(
                            row["OriginalValue"]
                        ):

                            continue

                        expected_integer = (
                            integer_scale(

                                row["OriginalValue"],

                                proposed_scale
                            )
                        )

                        sqlite_conversion_tested += 1

                        sqlite_conversion_failures += int(

                            row["ConvertedInteger"]

                            != expected_integer
                        )

                except Exception as error:

                    sqlite_conversion_error = str(
                        error
                    )

            exact_conversion_compatible = (

                bool(values)

                and integer_failures == 0

                and roundtrip_failures == 0
            )

            sqlite_conversion_compatible = (

                exact_conversion_compatible

                and sqlite_conversion_tested
                    == len(values)

                and sqlite_conversion_failures == 0

                and not sqlite_conversion_error
            )

            aggregate_range_safe = (

                absolute_integer_total
                <= SQLITE_INTEGER_MAX
            )

            reconstructed_total = (

                Decimal(integer_total)

                / (
                    Decimal(10)
                    ** proposed_scale
                )

                if exact_conversion_compatible

                else None
            )

            exact_aggregation_match = (

                exact_conversion_compatible

                and reconstructed_total
                    == exact_total
            )

            additive_candidate = (

                field not in NONADDITIVE_FIELDS
            )

            aggregation_compatible = (

                sqlite_conversion_compatible

                and aggregate_range_safe

                and exact_aggregation_match
            )

            precision_compatible_fields += int(

                sqlite_conversion_compatible
            )

            precision_review_fields += int(

                not sqlite_conversion_compatible
            )

            aggregation_compatible_fields += int(

                aggregation_compatible
            )

            add_report(

                "precision",

                Table_Name=table,

                Column_Name=field,

                Validated_Source_Type=source_type,

                Source_Record_Count=len(data[table]),

                Populated_Values=len(values),

                Missing_Values=(
                    len(data[table]) - len(values)
                ),

                Observed_Decimal_Places=observed_scale,

                Declared_Decimal_Scale=declared_scale,

                Proposed_Integer_Scale=proposed_scale,

                Scale_Multiplier=multiplier,

                Negative_Values=negative_count,

                Zero_Values=zero_count,

                Integer_Conversion_Failures=(
                    integer_failures
                ),

                Decimal_Roundtrip_Failures=(
                    roundtrip_failures
                ),

                SQLite_Conversions_Tested=(
                    sqlite_conversion_tested
                ),

                SQLite_Conversion_Failures=(
                    sqlite_conversion_failures
                ),

                SQLite_Conversion_Error=(
                    sqlite_conversion_error
                ),

                Exact_Integer_Compatible=(
                    exact_conversion_compatible
                ),

                SQLite_Conversion_Compatible=(
                    sqlite_conversion_compatible
                ),

                Currency_Confirmed=False,

                Business_Measure_Approved=False
            )

            add_report(

                "aggregation",

                Table_Name=table,

                Column_Name=field,

                Proposed_Integer_Scale=proposed_scale,

                Exact_Decimal_Total=text(exact_total),

                Scaled_Integer_Total=integer_total,

                Reconstructed_Decimal_Total=text(
                    reconstructed_total
                ),

                Exact_Aggregation_Difference=(

                    text(
                        exact_total
                        - reconstructed_total
                    )

                    if reconstructed_total is not None

                    else ""
                ),

                Maximum_Absolute_Integer=(
                    max_absolute_integer
                ),

                Sum_Of_Absolute_Integers=(
                    absolute_integer_total
                ),

                SQLite_Integer_Range_Safe=(
                    aggregate_range_safe
                ),

                Exact_Aggregation_Match=(
                    exact_aggregation_match
                ),

                Technical_Aggregation_Compatible=(
                    aggregation_compatible
                ),

                Additive_Measure_Candidate=(
                    additive_candidate
                ),

                Business_Aggregation_Approved=False
            )

            check(

                f"{table}.{field}: value population",

                len(data[table]),

                len(values)

                + sum(

                    missing(row[field])

                    for row in data[table]
                )
            )

            if not sqlite_conversion_compatible:

                issue(

                    "Review",

                    "Monetary precision",

                    f"{table}.{field} requires "

                    "alternative conversion or "

                    "additional precision assessment."
                )

    statistics.update({

        "monetary_fields":
            len(reports["precision"]),

        "numeric_values":
            total_numeric_values,

        "precision_compatible_fields":
            precision_compatible_fields,

        "precision_review_fields":
            precision_review_fields,

        "aggregation_compatible_fields":
            aggregation_compatible_fields
    })


    # ========================================================
    # 13. ANALYTICAL JOIN VALIDATION
    # ========================================================

    phase = "Analytical join validation"

    compatible_relationships = 0

    declared_count = 0

    fanout_relationships = 0

    for (

        parent_table,

        parent_key,

        child_table,

        child_key

    ) in RELATIONSHIP_SPECS:

        require_fields(
            parent_table,
            [parent_key]
        )

        require_fields(
            child_table,
            [child_key]
        )

        parents = index_rows(

            parent_table,

            parent_key
        )

        child_counts = Counter()

        missing_child_keys = 0
        unmatched_child_keys = 0

        for row in data[child_table]:

            value = row[child_key]

            if missing(value):

                missing_child_keys += 1
                continue

            if value not in parents:

                unmatched_child_keys += 1
                continue

            child_counts[value] += 1

        matched_children = sum(
            child_counts.values()
        )

        parent_without_children = sum(

            key not in child_counts

            for key in parents
        )

        maximum_children = max(

            child_counts.values(),

            default=0
        )

        relationship_declared = (

            (

                parent_table,

                parent_key,

                child_table,

                child_key

            ) in declared_relationships
        )

        compatible = (

            matched_children > 0

            and unmatched_child_keys == 0
        )

        compatible_relationships += int(
            compatible
        )

        declared_count += int(
            relationship_declared
        )

        fanout_risk = maximum_children > 1

        fanout_relationships += int(
            fanout_risk
        )

        parent_left_join_rows = sum(

            max(
                1,
                child_counts.get(key, 0)
            )

            for key in parents
        )

        parent_left_join_extra_rows = (

            parent_left_join_rows

            - len(parents)
        )

        child_left_join_rows = (

            matched_children

            + unmatched_child_keys

            + missing_child_keys
        )

        name = (

            f"{parent_table}.{parent_key}"

            f" -> "

            f"{child_table}.{child_key}"
        )

        check(

            f"Join population: {name}",

            len(data[child_table]),

            child_left_join_rows
        )

        # Independently verify the calculated join
        # cardinality against actual SQLite joins.

        actual_parent_left_join_rows = (

            connection.execute(f"""
                SELECT COUNT(*)
                FROM {qi(parent_table)} AS p

                LEFT JOIN {qi(child_table)} AS c

                    ON p.{qi(parent_key)}
                    = c.{qi(child_key)}
            """).fetchone()[0]
        )

        check(

            f"SQLite join row count: {name}",

            parent_left_join_rows,

            actual_parent_left_join_rows
        )

        if relationship_declared:

            check(

                f"Declared FK unmatched rows: {name}",

                0,

                unmatched_child_keys
            )

        add_report(

            "relationships",

            Parent_Table=parent_table,

            Parent_Key=parent_key,

            Child_Table=child_table,

            Child_Key=child_key,

            Parent_Records=len(parents),

            Child_Records=len(data[child_table]),

            Matched_Child_Records=matched_children,

            Missing_Child_Keys=missing_child_keys,

            Unmatched_Child_Keys=unmatched_child_keys,

            Parents_Without_Children=(
                parent_without_children
            ),

            Maximum_Children_Per_Parent=(
                maximum_children
            ),

            Declared_Database_Foreign_Key=(
                relationship_declared
            ),

            Technical_Join_Compatible=compatible,

            Business_Join_Approved=False
        )

        add_report(

            "fanout",

            Parent_Table=parent_table,

            Parent_Key=parent_key,

            Child_Table=child_table,

            Child_Key=child_key,

            Original_Parent_Rows=len(parents),

            Parent_Left_Join_Rows=(
                parent_left_join_rows
            ),

            Extra_Parent_Rows_After_Join=(
                parent_left_join_extra_rows
            ),

            Maximum_Children_Per_Parent=(
                maximum_children
            ),

            Parent_Measure_Duplication_Risk=(
                fanout_risk
            ),

            Recommended_Join_Strategy=(

                "Aggregate child records to parent grain"

                if fanout_risk

                else "Preserve validated source grain"
            ),

            Direct_Fact_To_Fact_Aggregation_Approved=False
        )

        if not compatible:

            issue(

                "Review",

                "Analytical relationship",

                f"{name}: {unmatched_child_keys} "

                "unmatched populated keys or "

                "no observed matching records."
            )

    statistics.update({

        "relationships_assessed":
            len(reports["relationships"]),

        "compatible_relationships":
            compatible_relationships,

        "declared_relationships":
            declared_count,

        "fanout_relationships":
            fanout_relationships
    })


    # ========================================================
    # 14. MULTIPLE CHILD JOIN FAN-OUT
    # ========================================================

    phase = "Multiple child join fan-out"

    multiple_child_specs = [

        (

            "SalesOrder",

            "SalesOrderID",

            [

                (
                    "SalesOrderLine",
                    "SalesOrderID"
                ),

                (
                    "SalesInvoice",
                    "SalesOrderID"
                ),

                (
                    "Shipment",
                    "SalesOrderID"
                )
            ]
        ),

        (

            "SalesOrderLine",

            "SalesOrderLineID",

            [

                (
                    "SalesInvoiceLine",
                    "SalesOrderLineID"
                ),

                (
                    "ShipmentLine",
                    "SalesOrderLineID"
                )
            ]
        ),

        (

            "SalesInvoice",

            "SalesInvoiceID",

            [

                (
                    "SalesInvoiceLine",
                    "SalesInvoiceID"
                ),

                (
                    "CreditMemo",
                    "OriginalSalesInvoiceID"
                )
            ]
        ),

        (

            "ServiceEngagement",

            "ServiceEngagementID",

            [

                (
                    "ServiceTimeEntry",
                    "ServiceEngagementID"
                ),

                (
                    "ServiceBillingLine",
                    "ServiceEngagementID"
                )
            ]
        ),

        (

            "CreditMemo",

            "CreditMemoID",

            [

                (
                    "CreditMemoLine",
                    "CreditMemoID"
                ),

                (
                    "CustomerRefund",
                    "CreditMemoID"
                )
            ]
        )
    ]

    for (

        parent_table,

        parent_key,

        children

    ) in multiple_child_specs:

        parents = index_rows(

            parent_table,

            parent_key
        )

        counters = []

        for child_table, child_key in children:

            counters.append(

                Counter(

                    row[child_key]

                    for row in data[child_table]

                    if not missing(row[child_key])
                )
            )

        expanded_rows = 0

        affected_parents = 0

        maximum_expansion = 0

        for key in parents:

            expansion = 1

            for counter in counters:

                expansion *= max(

                    1,

                    counter.get(key, 0)
                )

            expanded_rows += expansion

            affected_parents += int(

                expansion > 1
            )

            maximum_expansion = max(

                maximum_expansion,

                expansion
            )

        add_report(

            "fanout",

            Assessment_Type=(
                "Multiple child join simulation"
            ),

            Parent_Table=parent_table,

            Parent_Key=parent_key,

            Child_Table="; ".join(

                table

                for table, _ in children
            ),

            Original_Parent_Rows=len(parents),

            Simulated_Left_Join_Rows=expanded_rows,

            Extra_Parent_Rows_After_Join=(

                expanded_rows - len(parents)
            ),

            Affected_Parent_Records=affected_parents,

            Maximum_Parent_Expansion=maximum_expansion,

            Parent_Measure_Duplication_Risk=(

                expanded_rows > len(parents)
            ),

            Recommended_Join_Strategy=(

                "Aggregate each child independently "

                "before combining at parent grain"
            ),

            Direct_Fact_To_Fact_Aggregation_Approved=False
        )

        check(

            f"{parent_table}: fan-out simulation valid",

            True,

            expanded_rows >= len(parents)
        )

    statistics["multi_child_assessments"] = len(
        multiple_child_specs
    )


    # ========================================================
    # 15. TRANSACTION ELIGIBILITY ASSESSMENT
    # ========================================================

    phase = "Transaction eligibility"

    status_fields = [

        "Status",

        "BillingStatus",

        "IsActive"
    ]

    for table, rows in data.items():

        for field in status_fields:

            if field not in schemas[table]:

                continue

            counts = Counter(

                "<NULL>"

                if missing(row[field])

                else str(row[field])

                for row in rows
            )

            check(

                f"{table}.{field}: status coverage",

                len(rows),

                sum(counts.values())
            )

            for status, count in sorted(
                counts.items()
            ):

                add_report(

                    "statuses",

                    Table_Name=table,

                    Status_Field=field,

                    Observed_Status=status,

                    Record_Count=count,

                    Percentage_Of_Table=percentage(

                        count,

                        len(rows)
                    ),

                    Proposed_Eligibility=(

                        "Retain in base analytical view"
                    ),

                    KPI_Filter_Status=(

                        "Pending business definition"
                    ),

                    Automatically_Excluded=False,

                    Eligibility_Approved=False
                )

    statistics["status_groups"] = len(
        reports["statuses"]
    )

    issue(

        "Review",

        "Transaction eligibility",

        "All observed statuses are retained in "

        "the proposed base analytical views. "

        "Business KPI exclusions remain unapproved."
    )


    # ========================================================
    # 16. PRICING EXCEPTION INVESTIGATION
    # ========================================================

    phase = "Pricing exception investigation"

    pricing_specs = [

        (
            "SalesOrderLine",
            "SalesOrderLineID"
        ),

        (
            "SalesInvoiceLine",
            "SalesInvoiceLineID"
        ),

        (
            "CreditMemoLine",
            "CreditMemoLineID"
        )
    ]

    pricing_counts = {}

    total_pricing_exceptions = 0

    for table, key in pricing_specs:

        require_fields(

            table,

            [

                key,

                "Quantity",

                "UnitPrice",

                "BaseListPrice",

                "Discount",

                "LineTotal",

                "PricingMethod"
            ]
        )

        matches = 0
        mismatches = 0
        excluded = 0

        difference_groups = Counter()

        for row in data[table]:

            required = [

                "Quantity",

                "UnitPrice",

                "Discount",

                "LineTotal"
            ]

            if any(

                missing(row[field])

                for field in required
            ):

                excluded += 1

                add_report(

                    "pricing",

                    Table_Name=table,

                    Transaction_ID=row[key],

                    Assessment_Status=(
                        "Missing formula input"
                    ),

                    Recorded_Line_Total=row["LineTotal"],

                    Recorded_Amount_Retained=True
                )

                continue

            quantity = dec(row["Quantity"])

            unit_price = dec(row["UnitPrice"])

            discount = dec(row["Discount"])

            actual = dec(row["LineTotal"])

            reconstructed = (

                quantity

                * unit_price

                * (
                    Decimal("1") - discount
                )
            )

            rounded = reconstructed.quantize(

                CENT,

                rounding=ROUND_HALF_UP
            )

            difference = actual - rounded

            if difference == ZERO:

                matches += 1
                continue

            mismatches += 1

            if abs(difference) <= CENT:

                category = (
                    "Difference no greater than 0.01"
                )

            else:

                category = (
                    "Difference greater than 0.01"
                )

            difference_groups[category] += 1

            add_report(

                "pricing",

                Table_Name=table,

                Transaction_ID=row[key],

                PricingMethod=row["PricingMethod"],

                Quantity=text(quantity),

                BaseListPrice=row["BaseListPrice"],

                UnitPrice=text(unit_price),

                Discount=text(discount),

                Recorded_Line_Total=text(actual),

                Reconstructed_Unrounded_Total=text(
                    reconstructed
                ),

                Reconstructed_Rounded_Total=text(
                    rounded
                ),

                Recorded_Minus_Reconstructed=text(
                    difference
                ),

                Absolute_Difference=text(
                    abs(difference)
                ),

                Assessment_Status=category,

                Recorded_Amount_Retained=True,

                Formula_Approved=False
            )

        check(

            f"{table}: pricing assessment population",

            len(data[table]),

            matches + mismatches + excluded
        )

        pricing_counts[table] = {

            "matches": matches,

            "mismatches": mismatches,

            "excluded": excluded,

            "difference_groups": dict(
                difference_groups
            )
        }

        total_pricing_exceptions += mismatches

    # Reconcile results with the exact candidate formula
    # already assessed by Script 17.

    previous_pricing = read_csv(

        VALIDATION
        / "164_sales_discount_formula_assessment.csv"
    )

    for table, _ in pricing_specs:

        candidates = [

            row

            for row in previous_pricing

            if row["Table_Name"] == table

            and row["Assessment"]
                == f"{table} pricing"

            and row["Record_Group"]
                == "ALL RECORDS"

            and row["Candidate_Formula"]
                == "Quantity * UnitPrice * (1 - Discount)"
        ]

        check(

            f"{table}: prior formula evidence",

            1,

            len(candidates)
        )

        check(

            f"{table}: pricing matches reconciled",

            int(
                candidates[0]["Rounded_Matches"]
            ),

            pricing_counts[table]["matches"]
        )

        check(

            f"{table}: pricing mismatches reconciled",

            int(
                candidates[0]["Rounded_Mismatches"]
            ),

            pricing_counts[table]["mismatches"]
        )

    statistics["pricing_counts"] = pricing_counts

    statistics["pricing_exceptions"] = (
        total_pricing_exceptions
    )

    issue(

        "Review",

        "Pricing formula",

        "Recorded LineTotal remains authoritative "

        "for provisional commercial analysis. "

        "Formula discrepancies are not overwritten."
    )


    # ========================================================
    # 17. FULFILMENT SCOPE ASSESSMENT
    # ========================================================

    phase = "Fulfilment scope assessment"

    orders = index_rows(

        "SalesOrder",

        "SalesOrderID"
    )

    order_lines = index_rows(

        "SalesOrderLine",

        "SalesOrderLineID"
    )

    shipment_lines = group_rows(

        "ShipmentLine",

        "SalesOrderLineID"
    )

    # Discover item attributes rather than assuming
    # unverified names for item types or units.

    item_schema = {

        row["name"]

        for row in connection.execute(
            'PRAGMA table_info("Item")'
        )
    }

    item_attributes = [

        field

        for field in [

            "ItemType",

            "ItemCategory",

            "Category",

            "ProductType",

            "UnitOfMeasure",

            "UOM",

            "BaseUOM",

            "BaseUnitOfMeasure",

            "IsService"
        ]

        if field in item_schema
    ]

    check(

        "Item master identifier available",

        True,

        "ItemID" in item_schema
    )

    selected_item_fields = [

        "ItemID",

        *item_attributes
    ]

    item_query = (

        "SELECT "

        + ", ".join(

            qi(field)

            for field in selected_item_fields
        )

        + ' FROM "Item"'
    )

    items = {}

    for row in connection.execute(
        item_query
    ):

        item_id = row["ItemID"]

        if item_id in items:

            raise RuntimeError(

                f"Duplicate ItemID: {item_id}"
            )

        items[item_id] = dict(row)

    fulfilment_groups = defaultdict(

        lambda: {

            "lines": 0,

            "fully_shipped": 0,

            "partially_shipped": 0,

            "no_shipment": 0,

            "overshipped": 0,

            "not_comparable": 0,

            "ordered": ZERO,

            "shipped": ZERO,

            "capped": ZERO
        }
    )

    missing_item_links = 0

    for line_id, line in order_lines.items():

        order = orders.get(

            line["SalesOrderID"]
        )

        item = items.get(
            line["ItemID"]
        )

        if item is None:

            missing_item_links += 1

        item_description = (

            "; ".join(

                f"{field}={item.get(field)}"

                for field in item_attributes
            )

            if item and item_attributes

            else "Item classification unconfirmed"
        )

        group_key = (

            str(
                order["Status"]
                if order else "<UNMATCHED>"
            ),

            str(line["ItemID"]),

            item_description
        )

        group = fulfilment_groups[group_key]

        group["lines"] += 1

        linked = shipment_lines.get(

            line_id,

            []
        )

        shipped, _, absent = sum_field(

            linked,

            "QuantityShipped"
        )

        if missing(line["Quantity"]):

            group["not_comparable"] += 1
            continue

        ordered = dec(
            line["Quantity"]
        )

        if (

            ordered <= ZERO

            or shipped < ZERO

            or absent > 0
        ):

            group["not_comparable"] += 1
            continue

        group["ordered"] += ordered

        group["shipped"] += shipped

        group["capped"] += min(

            ordered,

            shipped
        )

        if shipped == ZERO:

            group["no_shipment"] += 1

        elif shipped < ordered:

            group["partially_shipped"] += 1

        elif shipped == ordered:

            group["fully_shipped"] += 1

        else:

            group["overshipped"] += 1

    for (

        status,

        item_id,

        item_description

    ), group in sorted(
        fulfilment_groups.items()
    ):

        add_report(

            "fulfilment",

            Order_Status=status,

            ItemID=item_id,

            Observed_Item_Attributes=item_description,

            Order_Line_Count=group["lines"],

            Fully_Shipped=group["fully_shipped"],

            Partially_Shipped=group["partially_shipped"],

            No_Observed_Shipment=group["no_shipment"],

            Overshipped=group["overshipped"],

            Not_Comparable=group["not_comparable"],

            Ordered_Quantity=text(group["ordered"]),

            Observed_Shipped_Quantity=text(
                group["shipped"]
            ),

            Capped_Shipped_Quantity=text(
                group["capped"]
            ),

            Diagnostic_Fulfilment_Pct=percentage(

                group["capped"],

                group["ordered"]
            ),

            Compatible_Unit_Confirmed=False,

            Order_Status_Filter_Approved=False,

            Enterprise_Aggregation_Approved=False
        )

    check(

        "Fulfilment scope population",

        len(order_lines),

        sum(

            group["lines"]

            for group in fulfilment_groups.values()
        )
    )

    fulfilment_totals = {

        field: sum(

            group[field]

            for group in fulfilment_groups.values()
        )

        for field in [

            "fully_shipped",

            "partially_shipped",

            "no_shipment",

            "overshipped",

            "not_comparable"
        ]
    }

    check(

        "Fulfilment classification population",

        len(order_lines),

        sum(fulfilment_totals.values())
    )

    check(

        "Fully shipped lines reconciled",

        int(

            certification_value(

                previous_summary,

                "Fully shipped"

            ).replace(",", "")
        ),

        fulfilment_totals["fully_shipped"]
    )

    check(

        "Partially shipped lines reconciled",

        int(

            certification_value(

                previous_summary,

                "Partially shipped"

            ).replace(",", "")
        ),

        fulfilment_totals["partially_shipped"]
    )

    check(

        "Unshipped lines reconciled",

        int(

            certification_value(

                previous_summary,

                "No observed shipment"

            ).replace(",", "")
        ),

        fulfilment_totals["no_shipment"]
    )

    statistics.update({

        "fulfilment_groups":
            len(fulfilment_groups),

        "fulfilment_totals":
            fulfilment_totals,

        "item_attributes":
            item_attributes,

        "missing_item_links":
            missing_item_links
    })

    issue(

        "Review",

        "Fulfilment scope",

        "Item-level fulfilment diagnostics are "

        "retained separately. Service classification, "

        "units of measure, status eligibility and "

        "observation cutoffs remain unapproved."
    )


    # ========================================================
    # 18. COMMISSION ALLOCATION ASSESSMENT
    # ========================================================

    phase = "Commission allocation assessment"

    accruals = index_rows(

        "SalesCommissionAccrual",

        "SalesCommissionAccrualID"
    )

    adjustments = index_rows(

        "SalesCommissionAdjustment",

        "SalesCommissionAdjustmentID"
    )

    payments = index_rows(

        "SalesCommissionPayment",

        "SalesCommissionPaymentID"
    )

    allocation_rows = data[
        "SalesCommissionPaymentLine"
    ]

    source_tables = {

        "SalesCommissionAccrual": (

            accruals,

            "CommissionAmount"
        ),

        "SalesCommissionAdjustment": (

            adjustments,

            "CommissionAdjustmentAmount"
        )
    }

    document_type_counts = Counter()

    matched_source_records = 0

    unmatched_source_records = 0

    unknown_source_types = 0

    exact_amount_matches = 0

    sign_reversed_matches = 0

    amount_mismatches = 0

    amount_not_comparable = 0

    source_usage = Counter()

    for row in allocation_rows:

        source_type = row[
            "SourceDocumentType"
        ]

        document_id = row[
            "SourceDocumentID"
        ]

        source_line_id = row[
            "SourceLineID"
        ]

        document_type_counts[
            str(source_type)
        ] += 1

        source = None

        matched_key = ""

        source_field = ""

        candidate_conflict = False

        if source_type in source_tables:

            source_index, source_field = (

                source_tables[source_type]
            )

            document_match = source_index.get(
                document_id
            )

            line_match = source_index.get(
                source_line_id
            )

            if (

                document_match is not None

                and line_match is not None

                and document_id != source_line_id
            ):

                candidate_conflict = True

            elif document_match is not None:

                source = document_match

                matched_key = "SourceDocumentID"

            elif line_match is not None:

                source = line_match

                matched_key = "SourceLineID"

            if source is not None:

                matched_source_records += 1

                source_usage[(

                    source_type,

                    source[
                        primary_keys[source_type]
                    ]

                )] += 1

            else:

                unmatched_source_records += 1

        else:

            unknown_source_types += 1

        payment_amount = (

            dec(row["Amount"])

            if not missing(row["Amount"])

            else None
        )

        source_amount = (

            dec(source[source_field])

            if source is not None

            and not missing(
                source[source_field]
            )

            else None
        )

        comparable = (

            payment_amount is not None

            and source_amount is not None
        )

        if not comparable:

            classification = "Not comparable"

            amount_not_comparable += 1

        elif payment_amount == source_amount:

            classification = "Exact amount match"

            exact_amount_matches += 1

        elif payment_amount == -source_amount:

            classification = "Sign-reversed match"

            sign_reversed_matches += 1

        else:

            classification = "Amount mismatch"

            amount_mismatches += 1

        add_report(

            "commission",

            SalesCommissionPaymentLineID=(

                row[
                    "SalesCommissionPaymentLineID"
                ]
            ),

            SalesCommissionPaymentID=(

                row[
                    "SalesCommissionPaymentID"
                ]
            ),

            SourceDocumentType=source_type,

            SourceDocumentID=document_id,

            SourceLineID=source_line_id,

            Source_Matched=source is not None,

            Candidate_Matched_Key=matched_key,

            Conflicting_Candidate_Keys=(
                candidate_conflict
            ),

            Source_Amount_Field=source_field,

            Allocation_Amount=text(payment_amount),

            Matched_Source_Amount=text(source_amount),

            Amount_Classification=classification,

            Parent_Payment_Matched=(

                row["SalesCommissionPaymentID"]

                in payments
            ),

            Source_Allocation_Approved=False
        )

    check(

        "Commission allocation population",

        len(allocation_rows),

        matched_source_records

        + unmatched_source_records

        + unknown_source_types
    )

    check(

        "Commission amount classification",

        len(allocation_rows),

        exact_amount_matches

        + sign_reversed_matches

        + amount_mismatches

        + amount_not_comparable
    )

    repeated_source_records = sum(

        count > 1

        for count in source_usage.values()
    )

    statistics.update({

        "commission_allocation_records":
            len(allocation_rows),

        "commission_matched_sources":
            matched_source_records,

        "commission_unmatched_sources":
            unmatched_source_records,

        "commission_unknown_types":
            unknown_source_types,

        "commission_exact_amount_matches":
            exact_amount_matches,

        "commission_sign_reversed_matches":
            sign_reversed_matches,

        "commission_amount_mismatches":
            amount_mismatches,

        "commission_not_comparable":
            amount_not_comparable,

        "commission_repeated_sources":
            repeated_source_records,

        "commission_document_types":
            dict(document_type_counts)
    })

    issue(

        "Review",

        "Commission allocation",

        "Exact source type and identifier matches "

        "are diagnostic. Repeated allocations, "

        "partial payments and adjustment signs "

        "require semantic approval."
    )


    # ========================================================
    # 19. SALES AND FINANCIAL POSTING RECONCILIATION
    # ========================================================

    phase = "Financial posting reconciliation"

    ledger_groups = defaultdict(

        lambda: {

            "records": 0,

            "debit": ZERO,

            "credit": ZERO
        }
    )

    document_postings = defaultdict(

        lambda: {

            "records": 0,

            "debit": ZERO,

            "credit": ZERO,

            "revenue": ZERO,

            "contra_revenue": ZERO,

            "commission_expense": ZERO
        }
    )

    ledger_count = 0

    ledger_debit = ZERO

    ledger_credit = ZERO

    query = """
        SELECT

            FiscalYear,

            SourceDocumentType,

            SourceDocumentID,

            AccountID,

            AccountNumber,

            AccountName,

            FinancialCategory,

            ManagementExpenseCategory,

            TransactionClassification,

            OriginalDebit,

            OriginalCredit

        FROM vw_fin_general_ledger
    """

    for row in connection.execute(query):

        debit = dec(
            row["OriginalDebit"]
        )

        credit = dec(
            row["OriginalCredit"]
        )

        ledger_count += 1

        ledger_debit += debit

        ledger_credit += credit

        document_type = row[
            "SourceDocumentType"
        ]

        document_id = row[
            "SourceDocumentID"
        ]

        category = row[
            "FinancialCategory"
        ]

        classification = row[
            "TransactionClassification"
        ]

        group_key = (

            row["FiscalYear"],

            document_type,

            row["AccountID"],

            row["AccountNumber"],

            row["AccountName"],

            category,

            classification
        )

        group = ledger_groups[group_key]

        group["records"] += 1

        group["debit"] += debit

        group["credit"] += credit

        if classification != "Ordinary":

            continue

        document = document_postings[(

            document_type,

            document_id
        )]

        document["records"] += 1

        document["debit"] += debit

        document["credit"] += credit

        if category == "Gross Operating Revenue":

            document["revenue"] += (

                credit - debit
            )

        elif category == "Contra Revenue":

            document["contra_revenue"] += (

                debit - credit
            )

        if (

            row["ManagementExpenseCategory"]

            == "Sales Commissions"
        ):

            document["commission_expense"] += (

                debit - credit
            )

    check(

        "Financial ledger records preserved",

        EXPECTED_LEDGER_RECORDS,

        ledger_count
    )

    check(

        "Financial ledger debit preserved",

        EXPECTED_LEDGER_TOTAL,

        ledger_debit
    )

    check(

        "Financial ledger credit preserved",

        EXPECTED_LEDGER_TOTAL,

        ledger_credit
    )

    check(

        "Financial ledger balance",

        ZERO,

        ledger_debit - ledger_credit
    )

    for key, values in ledger_groups.items():

        (

            year,

            document_type,

            account_id,

            account_number,

            account_name,

            category,

            classification

        ) = key

        add_report(

            "financial",

            Assessment_Type=(
                "Account-level document postings"
            ),

            FiscalYear=year,

            SourceDocumentType=document_type,

            AccountID=account_id,

            AccountNumber=account_number,

            AccountName=account_name,

            FinancialCategory=category,

            TransactionClassification=classification,

            Ledger_Record_Count=values["records"],

            Exact_Debit=text(values["debit"]),

            Exact_Credit=text(values["credit"]),

            Net_Debit=text(

                values["debit"]

                - values["credit"]
            ),

            Business_Posting_Approved=False
        )

    financial_specs = [

        (

            "SalesInvoice",

            "SalesInvoiceID",

            "SubTotal",

            "revenue"
        ),

        (

            "CreditMemo",

            "CreditMemoID",

            "SubTotal",

            "contra_revenue"
        ),

        (

            "SalesCommissionAccrual",

            "SalesCommissionAccrualID",

            "CommissionAmount",

            "commission_expense"
        ),

        (

            "SalesCommissionAdjustment",

            "SalesCommissionAdjustmentID",

            "CommissionAdjustmentAmount",

            "commission_expense"
        )
    ]

    financial_match_summary = {}

    for (

        table,

        key,

        source_field,

        ledger_measure

    ) in financial_specs:

        source_count = 0

        matched_count = 0

        unmatched_count = 0

        comparable_count = 0

        exact_match_count = 0

        source_total = ZERO

        ledger_total = ZERO

        for row in data[table]:

            source_count += 1

            document_id = row[key]

            posting = document_postings.get((

                table,

                document_id
            ))

            if posting is None:

                unmatched_count += 1

            else:

                matched_count += 1

            source_amount = (

                dec(row[source_field])

                if not missing(
                    row[source_field]
                )

                else None
            )

            ledger_amount = (

                posting[ledger_measure]

                if posting is not None

                else None
            )

            comparable = (

                source_amount is not None

                and ledger_amount is not None
            )

            difference = None

            exact_match = False

            if comparable:

                comparable_count += 1

                source_total += source_amount

                ledger_total += ledger_amount

                difference = (

                    source_amount

                    - ledger_amount
                )

                exact_match = (

                    difference == ZERO
                )

                exact_match_count += int(
                    exact_match
                )

            add_report(

                "financial",

                Assessment_Type=(
                    "Commercial document comparison"
                ),

                Source_Table=table,

                Source_Document_ID=document_id,

                Source_Amount_Field=source_field,

                Source_Amount=text(source_amount),

                Candidate_Ledger_Measure=ledger_measure,

                Candidate_Ledger_Amount=text(
                    ledger_amount
                ),

                Ledger_Document_Matched=(

                    posting is not None
                ),

                Ledger_Record_Count=(

                    posting["records"]

                    if posting else 0
                ),

                Comparable=comparable,

                Exact_Amount_Match=exact_match,

                Source_Minus_Ledger=text(difference),

                Financial_Recognition_Approved=False
            )

        check(

            f"{table}: financial link population",

            source_count,

            matched_count + unmatched_count
        )

        financial_match_summary[table] = {

            "source_records": source_count,

            "matched": matched_count,

            "unmatched": unmatched_count,

            "comparable": comparable_count,

            "exact_matches": exact_match_count,

            "comparable_source_total":
                text(source_total),

            "comparable_ledger_total":
                text(ledger_total),

            "difference":
                text(source_total - ledger_total)
        }

    statistics["financial_match_summary"] = (

        financial_match_summary
    )

    statistics["ledger_groups"] = len(
        ledger_groups
    )

    issue(

        "Review",

        "Financial integration",

        "Commercial-to-ledger comparisons use "

        "exact document type and identifier matches "

        "with provisional account classifications. "

        "Freight, credits, timing and commission "

        "sign conventions may explain differences. "

        "No recognition policy is approved."
    )


    # ========================================================
    # 20. PROPOSED SALES SQL VIEW ARCHITECTURE
    # ========================================================

    phase = "Proposed SQL view architecture"

    view_definitions = [

        (
            1,

            "vw_sales_customer",

            "Customer master dimension",

            "CustomerID",

            "Customer",

            "Customer segment, region, industry, "

            "master status and acquisition date",

            "None"
        ),

        (
            2,

            "vw_sales_order_header",

            "Order header fact",

            "SalesOrderID",

            "SalesOrder; Customer",

            "Recorded order total and order status",

            "vw_sales_customer"
        ),

        (
            3,

            "vw_sales_order_line",

            "Order line fact",

            "SalesOrderLineID",

            "SalesOrderLine; SalesOrder; Item",

            "Recorded quantity, pricing and line total",

            "vw_sales_order_header"
        ),

        (
            4,

            "vw_sales_invoice_header",

            "Invoice header fact",

            "SalesInvoiceID",

            "SalesInvoice; Customer",

            "Subtotal, freight, tax and grand total",

            "vw_sales_customer"
        ),

        (
            5,

            "vw_sales_invoice_line",

            "Invoice line fact",

            "SalesInvoiceLine; SalesInvoice; Item",

            "SalesInvoiceLine; SalesInvoice; Item",

            "Recorded invoice quantity and line value",

            "vw_sales_invoice_header"
        ),

        (
            6,

            "vw_sales_shipment_line",

            "Shipment line fact",

            "ShipmentLineID",

            "ShipmentLine; Shipment; SalesOrderLine",

            "Shipped quantity, delivery date and cost",

            "vw_sales_order_line"
        ),

        (
            7,

            "vw_sales_order_fulfilment",

            "Order line fulfilment fact",

            "SalesOrderLineID",

            "SalesOrderLine; ShipmentLine; Shipment",

            "Aggregated shipment quantity and "

            "diagnostic fulfilment classification",

            "vw_sales_order_line; "

            "vw_sales_shipment_line"
        ),

        (
            8,

            "vw_sales_return_line",

            "Return line fact",

            "SalesReturnLineID",

            "SalesReturnLine; SalesReturn; ShipmentLine",

            "Returned quantity and return reason",

            "vw_sales_shipment_line"
        ),

        (
            9,

            "vw_sales_shipment_return_summary",

            "Shipment line return fact",

            "ShipmentLineID",

            "ShipmentLine; SalesReturnLine",

            "Aggregated returned quantity "

            "at shipment line grain",

            "vw_sales_shipment_line; "

            "vw_sales_return_line"
        ),

        (
            10,

            "vw_sales_credit_memo",

            "Credit memo header fact",

            "CreditMemoID",

            "CreditMemo",

            "Recorded credit subtotal and grand total",

            "None"
        ),

        (
            11,

            "vw_sales_customer_refund",

            "Customer refund fact",

            "CustomerRefundID",

            "CustomerRefund",

            "Recorded customer refund amount",

            "None"
        ),

        (
            12,

            "vw_sales_service_billing",

            "Service billing line fact",

            "ServiceBillingLineID",

            "ServiceBillingLine; ServiceEngagement",

            "Recorded billed hours and billing amount",

            "None"
        ),

        (
            13,

            "vw_sales_service_time",

            "Service time entry fact",

            "ServiceTimeEntryID",

            "ServiceTimeEntry; ServiceEngagement",

            "Billable hours, nonbillable hours "

            "and recorded labour cost",

            "None"
        ),

        (
            14,

            "vw_sales_service_engagement_summary",

            "Service engagement summary",

            "ServiceEngagementID",

            "ServiceEngagement; ServiceTimeEntry; "

            "ServiceBillingLine",

            "Independently aggregated billing "

            "and recorded labour cost",

            "vw_sales_service_billing; "

            "vw_sales_service_time"
        ),

        (
            15,

            "vw_sales_commission_accrual",

            "Commission accrual fact",

            "SalesCommissionAccrualID",

            "SalesCommissionAccrual",

            "Recorded accrued commission",

            "None"
        ),

        (
            16,

            "vw_sales_commission_adjustment",

            "Commission adjustment fact",

            "SalesCommissionAdjustmentID",

            "SalesCommissionAdjustment",

            "Recorded commission adjustments",

            "None"
        ),

        (
            17,

            "vw_sales_commission_payment",

            "Commission payment fact",

            "SalesCommissionPaymentID",

            "SalesCommissionPayment",

            "Gross accrual, adjustment and net payment",

            "None"
        ),

        (
            18,

            "vw_sales_customer_monthly_activity",

            "Customer-month activity summary",

            "CustomerID + CalendarYear + CalendarMonth",

            "SalesOrder; Customer",

            "Observed orders and order value",

            "vw_sales_order_header"
        ),

        (
            19,

            "vw_sales_monthly_order_performance",

            "Monthly order summary",

            "CalendarYear + CalendarMonth",

            "SalesOrder",

            "Observed order count, order value "

            "and average order value",

            "vw_sales_order_header"
        ),

        (
            20,

            "vw_sales_monthly_invoice_performance",

            "Monthly invoice summary",

            "CalendarYear + CalendarMonth",

            "SalesInvoice",

            "Observed invoice subtotal, freight, "

            "tax and grand total",

            "vw_sales_invoice_header"
        )
    ]

    for (

        sequence,

        view_name,

        grain,

        key,

        sources,

        measures,

        dependencies

    ) in view_definitions:

        # Correct the invoice-line key explicitly.

        if view_name == "vw_sales_invoice_line":

            key = "SalesInvoiceLineID"

        source_tables_required = [

            name.strip()

            for name in sources.split(";")
        ]

        missing_sources = [

            table

            for table in source_tables_required

            if table not in enterprise_tables
        ]

        check(

            f"{view_name}: source availability",

            [],

            missing_sources
        )

        add_report(

            "views",

            Proposed_Creation_Order=sequence,

            View_Name=view_name,

            Analytical_Grain=grain,

            Proposed_Unique_Key=key,

            Required_Source_Tables=sources,

            Proposed_Measures=measures,

            Proposed_View_Dependencies=dependencies,

            Recorded_Monetary_Amounts_Retained=True,

            Status_Exclusions_Approved=False,

            Cross_Fact_Aggregation_Approved=False,

            Currency_Confirmed=False,

            Source_Tables_Available=True,

            Proposed_Implementation_Status=(

                "Candidate for controlled development"
            ),

            SQL_View_Created=False,

            SQL_View_Validated=False,

            Production_Promotion_Approved=False
        )

    proposed_view_names = {

        row["View_Name"]

        for row in reports["views"]
    }

    check(

        "Unique proposed sales views",

        len(reports["views"]),

        len(proposed_view_names)
    )

    check(

        "Existing sales view name conflicts",

        set(),

        proposed_view_names & existing_views
    )

    # Validate dependency order.

    completed_views = set()

    for row in reports["views"]:

        dependencies = [

            name.strip()

            for name in row[
                "Proposed_View_Dependencies"
            ].split(";")

            if name.strip() != "None"
        ]

        check(

            f"{row['View_Name']}: dependency order",

            True,

            set(dependencies).issubset(
                completed_views
            )
        )

        completed_views.add(
            row["View_Name"]
        )

    statistics["proposed_views"] = len(
        reports["views"]
    )


    # ========================================================
    # 21. KPI IMPLEMENTATION READINESS
    # ========================================================

    phase = "KPI implementation readiness"

    previous_kpis = read_csv(

        VALIDATION
        / "173_sales_kpi_definition_register.csv"
    )

    check(

        "Previous sales KPI definitions",

        12,

        len(previous_kpis)
    )

    check(

        "Previous KPI run consistency",

        {previous_run_id},

        {

            row["Run_ID"]

            for row in previous_kpis
        }
    )

    kpi_view_mapping = {

        "SAL01": (

            "vw_sales_order_header",

            "Provisional recorded order value"
        ),

        "SAL02": (

            "vw_sales_order_header",

            "Provisional observed order count"
        ),

        "SAL03": (

            "vw_sales_monthly_order_performance",

            "Provisional average observed order value"
        ),

        "SAL04": (

            "vw_sales_monthly_order_performance",

            "Deferred until comparable period "

            "coverage is approved"
        ),

        "SAL05": (

            "vw_sales_customer_monthly_activity",

            "Provisional observed purchasing customers"
        ),

        "SAL06": (

            "vw_sales_customer_monthly_activity",

            "Diagnostic customer repeat activity"
        ),

        "SAL07": (

            "vw_sales_customer_monthly_activity",

            "Deferred business retention approval"
        ),

        "SAL08": (

            "vw_sales_invoice_header; "

            "vw_sales_credit_memo",

            "Deferred recognised revenue concentration"
        ),

        "SAL09": (

            "vw_sales_shipment_return_summary",

            "Diagnostic item-level return rate"
        ),

        "SAL10": (

            "vw_sales_order_line",

            "Deferred discount formula approval"
        ),

        "SAL11": (

            "vw_sales_order_fulfilment",

            "Diagnostic order line fulfilment"
        ),

        "SAL12": (

            "vw_sales_service_billing",

            "Provisional recorded service billing value"
        )
    }

    for row in previous_kpis:

        kpi_id = row["KPI_ID"]

        if kpi_id not in kpi_view_mapping:

            raise RuntimeError(

                f"Unexpected KPI identifier: {kpi_id}"
            )

        proposed_views, readiness = (

            kpi_view_mapping[kpi_id]
        )

        required_views = {

            name.strip()

            for name in proposed_views.split(";")
        }

        check(

            f"{kpi_id}: proposed view coverage",

            True,

            required_views.issubset(
                proposed_view_names
            )
        )

        add_report(

            "kpis",

            KPI_ID=kpi_id,

            KPI_Name=row["KPI_Name"],

            Previous_Definition_Readiness=(

                row["Definition_Readiness"]
            ),

            Proposed_Formula=row[
                "Proposed_Formula"
            ],

            Proposed_SQL_Views=proposed_views,

            Implementation_Readiness=readiness,

            Required_Review=row["Required_Review"],

            Business_Formula_Approved=False,

            KPI_Validated=False,

            KPI_Certified=False,

            SQL_View_Implemented=False
        )

    check(

        "Sales KPI implementation mapping",

        12,

        len(reports["kpis"])
    )


    # ========================================================
    # 22. OUTSTANDING BUSINESS REVIEW REQUIREMENTS
    # ========================================================

    phase = "Outstanding business review"

    review_requirements = [

        (

            "Currency confirmation",

            "Fourteen USD price lists do not "

            "independently establish the reporting "

            "currency of all commercial transactions."
        ),

        (

            "Pricing methodology",

            "The candidate discount formula does not "

            "reproduce every recorded transaction."
        ),

        (

            "Precision policy",

            "Use a field-specific validated scale. "

            "Do not automatically assume every "

            "monetary or rate field uses two decimals."
        ),

        (

            "Customer status",

            "Master customer status and observed "

            "purchasing activity are distinct measures."
        ),

        (

            "Customer retention",

            "Retention requires comparable periods "

            "and approved transaction eligibility."
        ),

        (

            "Header-line overlap",

            "Order and invoice header values must "

            "not be added to corresponding line values."
        ),

        (

            "Service revenue overlap",

            "Service billing may already be included "

            "in invoice line values."
        ),

        (

            "Shipment quantity",

            "Item quantities and service quantities "

            "must not be aggregated indiscriminately."
        ),

        (

            "Return timing",

            "Return cohorts require shipment dates "

            "and an explicit observation cutoff."
        ),

        (

            "Commission settlement",

            "Accruals, adjustments and payments "

            "represent different financial events."
        ),

        (

            "Financial recognition",

            "Commercial transaction amounts are "

            "not automatically recognised revenue."
        ),

        (

            "Historical classification",

            "Current customer and item attributes "

            "may not represent historical classifications."
        ),

        (

            "Profitability",

            "Service billing less recorded labour "

            "cost is not full service profitability."
        ),

        (

            "Proposed SQL architecture",

            "The proposed 20 views require controlled "

            "development and independent validation."
        )
    ]

    for area, message in review_requirements:

        issue(

            "Review",

            area,

            message
        )


    # ========================================================
    # 23. FINAL TECHNICAL CONTROLS
    # ========================================================

    phase = "Final technical controls"

    check(

        "Analytical grain register coverage",

        EXPECTED_SALES_TABLES,

        len(reports["grain"])
    )

    check(

        "Monetary precision report coverage",

        sum(

            len(fields)

            for fields in MONETARY_FIELDS.values()
        ),

        len(reports["precision"])
    )

    check(

        "Aggregation report coverage",

        len(reports["precision"]),

        len(reports["aggregation"])
    )

    check(

        "Relationship report coverage",

        len(RELATIONSHIP_SPECS),

        len(reports["relationships"])
    )

    check(

        "Pricing exception detail coverage",

        sum(

            result["mismatches"]

            + result["excluded"]

            for result in pricing_counts.values()
        ),

        len(reports["pricing"])
    )

    check(

        "Commission allocation detail coverage",

        len(allocation_rows),

        len(reports["commission"])
    )

    check(

        "Proposed sales view coverage",

        20,

        len(reports["views"])
    )

    check(

        "Certified sales KPIs",

        0,

        sum(

            row["KPI_Certified"]

            for row in reports["kpis"]
        )
    )

    check(

        "Created sales SQL views",

        0,

        sum(

            row["SQL_View_Created"]

            for row in reports["views"]
        )
    )

    check(

        "Database changes",

        0,

        connection.total_changes
    )

    final_views = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    check(

        "Existing SQL views unchanged",

        existing_views,

        final_views
    )

    execution_completed = True

    log(

        "Sales SQL preimplementation "

        "assessment completed."
    )


# ============================================================
# 24. ERROR HANDLING
# ============================================================

except BaseException as error:

    execution_completed = False

    issue(

        "Critical",

        "Execution",

        f"{type(error).__name__}: {error}"
    )

    log(traceback.format_exc())


# ============================================================
# 25. FINAL DATABASE PROTECTION
# ============================================================

finally:

    phase = "Final database protection"

    if connection is not None:

        try:

            connection.rollback()

            connection.close()

            log(

                "Read-only database "

                "connection closed."
            )

        except Exception as error:

            execution_completed = False

            issue(

                "Critical",

                "Database closure",

                str(error)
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

                    == EXPECTED_HASH
            ),

            fatal=False
        )

        check(

            "Final database sidecars absent",

            [],

            sidecars(),

            fatal=False
        )

    except Exception as error:

        execution_completed = False

        issue(

            "Critical",

            "Database protection",

            str(error)
        )


# ============================================================
# 26. VALIDATION REPORT GENERATION
# ============================================================

phase = "Report generation"

REPORT_FIELDS = {

    "grain": [

        "Run_ID",

        "Table_Name",

        "Primary_Key",

        "Proposed_Analytical_Grain"
    ],

    "precision": [

        "Run_ID",

        "Table_Name",

        "Column_Name",

        "Proposed_Integer_Scale"
    ],

    "aggregation": [

        "Run_ID",

        "Table_Name",

        "Column_Name",

        "Exact_Decimal_Total"
    ],

    "relationships": [

        "Run_ID",

        "Parent_Table",

        "Parent_Key",

        "Child_Table",

        "Child_Key"
    ],

    "fanout": [

        "Run_ID",

        "Parent_Table",

        "Child_Table",

        "Parent_Measure_Duplication_Risk"
    ],

    "statuses": [

        "Run_ID",

        "Table_Name",

        "Status_Field",

        "Observed_Status"
    ],

    "pricing": [

        "Run_ID",

        "Table_Name",

        "Transaction_ID",

        "Assessment_Status"
    ],

    "fulfilment": [

        "Run_ID",

        "Order_Status",

        "ItemID",

        "Order_Line_Count"
    ],

    "commission": [

        "Run_ID",

        "SalesCommissionPaymentLineID",

        "SourceDocumentType",

        "Amount_Classification"
    ],

    "financial": [

        "Run_ID",

        "Assessment_Type",

        "SourceDocumentType"
    ],

    "views": [

        "Run_ID",

        "Proposed_Creation_Order",

        "View_Name",

        "Analytical_Grain"
    ],

    "kpis": [

        "Run_ID",

        "KPI_ID",

        "KPI_Name",

        "Implementation_Readiness"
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

        "Area",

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

        "Report generation",

        str(error)
    )

    log(traceback.format_exc())


# ============================================================
# 27. FINAL ASSESSMENT STATUS
# ============================================================

database_unchanged = (

    database_hash_before is not None

    and database_hash_before

        == database_hash_after

        == EXPECTED_HASH
)

passed_controls = sum(

    row["Passed"]

    for row in reports["controls"]
)

failed_controls = (

    len(reports["controls"])

    - passed_controls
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

    if reports["controls"]

    else 0
)

assessment_passed = (

    execution_completed

    and reports_generated

    and database_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and len(reports["views"]) == 20

    and len(reports["kpis"]) == 12
)

elapsed = (

    datetime.now() - START_TIME

).total_seconds()


# ============================================================
# 28. EXECUTIVE SUMMARY
# ============================================================

summary = [

    "=" * 70,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "SALES SQL PREIMPLEMENTATION ASSESSMENT",

    "STAGE 4.7.3.3.1",

    "=" * 70,

    f"Run ID: {RUN_ID}",

    "",

    "DATABASE PROTECTION",

    "-" * 70,

    f"Database checksum before: "
    f"{database_hash_before}",

    f"Database checksum after: "
    f"{database_hash_after}",

    f"Production database unchanged: "
    f"{database_unchanged}",

    "",

    "SOURCE COVERAGE",

    "-" * 70,

    f"Sales tables assessed: {len(data)}",

    f"Sales records assessed: "
    f"{sum(len(rows) for rows in data.values()):,}",

    f"Sales attributes assessed: "
    f"{sum(len(cols) for cols in schemas.values())}",

    f"Analytical grains assessed: "
    f"{len(reports['grain'])}",

    "",

    "MONETARY PRECISION",

    "-" * 70,

    f"Monetary fields assessed: "
    f"{statistics.get('monetary_fields', 0)}",

    f"Populated numeric values assessed: "
    f"{statistics.get('numeric_values', 0):,}",

    f"SQLite integer-compatible fields: "
    f"{statistics.get('precision_compatible_fields', 0)}",

    f"Fields requiring precision review: "
    f"{statistics.get('precision_review_fields', 0)}",

    f"Technically compatible aggregation fields: "
    f"{statistics.get('aggregation_compatible_fields', 0)}",

    "Business monetary aggregation approved: False",

    "",

    "ANALYTICAL RELATIONSHIPS",

    "-" * 70,

    f"Relationships assessed: "
    f"{statistics.get('relationships_assessed', 0)}",

    f"Technically compatible relationships: "
    f"{statistics.get('compatible_relationships', 0)}",

    f"Declared database relationships assessed: "
    f"{statistics.get('declared_relationships', 0)}",

    f"Relationships with parent fan-out risk: "
    f"{statistics.get('fanout_relationships', 0)}",

    f"Multiple child fan-out simulations: "
    f"{statistics.get('multi_child_assessments', 0)}",

    "Analytical joins approved: 0",

    "",

    "TRANSACTION ELIGIBILITY",

    "-" * 70,

    f"Observed status groups: "
    f"{statistics.get('status_groups', 0)}",

    "Automatically excluded statuses: 0",

    "Business status filters approved: False",

    "",

    "PRICING EXCEPTIONS",

    "-" * 70,

    f"Pricing formula mismatches: "
    f"{statistics.get('pricing_exceptions', 0)}"
]

for table, result in statistics.get(

    "pricing_counts",

    {}

).items():

    summary.extend([

        "",

        f"{table}:",

        f"  Matches: {result['matches']:,}",

        f"  Mismatches: {result['mismatches']:,}",

        f"  Excluded: {result['excluded']:,}",

        f"  Difference groups: "
        f"{result['difference_groups']}"
    ])

summary.extend([

    "Recorded monetary amounts retained: True",

    "Reconstructed pricing formula approved: False",

    "",

    "FULFILMENT SCOPE",

    "-" * 70,

    f"Item-status fulfilment groups: "
    f"{statistics.get('fulfilment_groups', 0)}",

    f"Observed item classification fields: "
    f"{statistics.get('item_attributes', [])}",

    f"Unmatched item links: "
    f"{statistics.get('missing_item_links', 0)}"
])

for name, count in statistics.get(

    "fulfilment_totals",

    {}

).items():

    summary.append(

        f"{name}: {count:,}"
    )

summary.extend([

    "Enterprise quantity aggregation approved: False",

    "",

    "COMMISSION ALLOCATION",

    "-" * 70,

    f"Payment allocation records assessed: "
    f"{statistics.get('commission_allocation_records', 0):,}",

    f"Matched source records: "
    f"{statistics.get('commission_matched_sources', 0):,}",

    f"Unmatched source records: "
    f"{statistics.get('commission_unmatched_sources', 0):,}",

    f"Unrecognised source document types: "
    f"{statistics.get('commission_unknown_types', 0):,}",

    f"Exact amount matches: "
    f"{statistics.get('commission_exact_amount_matches', 0):,}",

    f"Sign-reversed amount matches: "
    f"{statistics.get('commission_sign_reversed_matches', 0):,}",

    f"Amount mismatches: "
    f"{statistics.get('commission_amount_mismatches', 0):,}",

    f"Noncomparable allocations: "
    f"{statistics.get('commission_not_comparable', 0):,}",

    f"Source records with repeated allocations: "
    f"{statistics.get('commission_repeated_sources', 0):,}",

    f"Observed source document types: "
    f"{statistics.get('commission_document_types', {})}",

    "Commission source allocation approved: False",

    "",

    "SALES AND FINANCIAL INTEGRATION",

    "-" * 70,

    f"Account-level posting groups: "
    f"{statistics.get('ledger_groups', 0):,}",

    f"Financial reconciliation records: "
    f"{len(reports['financial']):,}"
])

for table, result in statistics.get(

    "financial_match_summary",

    {}

).items():

    summary.extend([

        "",

        f"{table}:",

        f"  Source records: "
        f"{result['source_records']:,}",

        f"  Matched ledger documents: "
        f"{result['matched']:,}",

        f"  Unmatched source records: "
        f"{result['unmatched']:,}",

        f"  Comparable records: "
        f"{result['comparable']:,}",

        f"  Exact amount matches: "
        f"{result['exact_matches']:,}",

        f"  Comparable source total: "
        f"{result['comparable_source_total']}",

        f"  Comparable ledger total: "
        f"{result['comparable_ledger_total']}",

        f"  Source minus ledger: "
        f"{result['difference']}"
    ])

summary.extend([

    "",

    "Financial recognition approved: False",

    "Enterprise reporting currency confirmed: False",

    "",

    "PROPOSED SQL VIEW ARCHITECTURE",

    "-" * 70,

    f"Proposed sales SQL views: "
    f"{len(reports['views'])}"
])

for row in reports["views"]:

    summary.append(

        f"{row['Proposed_Creation_Order']:02d}. "

        f"{row['View_Name']}"
    )

summary.extend([

    "",

    "SALES KPI IMPLEMENTATION",

    "-" * 70,

    f"Sales KPI implementation mappings: "
    f"{len(reports['kpis'])}",

    "Sales KPIs validated: 0",

    "Sales KPIs certified: 0",

    "Sales SQL views created: 0",

    "Sales SQL views promoted: 0",

    "",

    "=" * 70,

    "FINAL SALES SQL PREIMPLEMENTATION STATUS",

    "=" * 70,

    f"Validation controls assessed: "
    f"{len(reports['controls'])}",

    f"Validation controls passed: "
    f"{passed_controls}",

    f"Validation controls failed: "
    f"{failed_controls}",

    f"Validation success rate: "
    f"{success_rate:.2f}%",

    f"Critical exceptions: "
    f"{critical_exceptions}",

    f"Review exceptions: "
    f"{review_exceptions}",

    f"Production database unchanged: "
    f"{database_unchanged}",

    f"Validation execution completed: "
    f"{execution_completed}",

    f"Validation reports generated: "
    f"{reports_generated}",

    f"Sales SQL preimplementation assessment passed: "
    f"{assessment_passed}",

    f"Ready for protected sales development setup: "
    f"{assessment_passed}",

    "Business metric approval completed: False",

    "Production promotion approved: False",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)


# ============================================================
# 29. PUBLISH FINAL RESULTS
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

        f"Summary saved: "

        f"{OUTPUTS['summary'].name}"
    )

    log(

        "Sales SQL preimplementation "

        "assessment passed: "

        f"{assessment_passed}"
    )

    log("=" * 70)

except BaseException as error:

    assessment_passed = False

    print(

        f"Final publication failed: {error}",

        flush=True
    )


# ============================================================
# 30. EXECUTION EXIT STATUS
# ============================================================

if not assessment_passed:

    raise SystemExit(1)

raise SystemExit(0)