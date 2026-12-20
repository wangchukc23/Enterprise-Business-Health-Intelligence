
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 37C1 - Inventory Independent Source Validation
Version: 1.0

Purpose:
    Independently validate inventory source records, monetary
    precision, analytical keys, movement eligibility, policy
    matching and database preservation.

Restrictions:
    - Read-only database access.
    - No source data modifications.
    - No SQL definition modifications.
    - No production promotion.
    - No business KPI certification.
"""

import csv
import json
import math
import sqlite3
import hashlib
import time
import traceback

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict, Counter


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DB_ROOT = SQL_ROOT / "Database"
DEV_ROOT = DB_ROOT / "Development"
VALIDATION = SQL_ROOT / "Validation"

SCRIPT = "37C1"
VERSION = "1.0"

PREVIOUS_RUN = "20261212_064555_613372"

EXPECTED_SUMMARY_HASH = (
    "86297C5238A154B74128C88ACC569389"
    "41660574D07B1FD951D02DBB1C54FFAE"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DB_ROOT
    / "Backups"
    / "Inventory_Independent_Source_Validation_Runs"
    / RUN_ID
)

DATABASES = {
    "Production":
        DB_ROOT / "enterprise_business_health.db",

    "Finance Development":
        DEV_ROOT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV_ROOT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV_ROOT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV_ROOT / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEV_ROOT / "enterprise_business_health_inventory_dev.db",
}

EXPECTED_HASHES = {
    "Production":
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Finance Development":
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0",

    "Sales Development":
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264",

    "Procurement Development":
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11",

    "Manufacturing Development":
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Inventory Development":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",
}

EXPECTED_VIEWS = 25
EXPECTED_ROWS = 689847
EXPECTED_COLUMNS = 348
EXPECTED_CELLS = 10489746

EXPECTED_MOVEMENTS = 145215
EXPECTED_ELIGIBLE_MOVEMENTS = 145209
EXPECTED_UNMATCHED_POLICIES = 589

MAX_EXCEPTION_DETAILS = 10000


# ============================================================
# 2. VALIDATION STORAGE
# ============================================================

controls = []
evidence = []
reconciliation = []
exceptions = []
inventory = []
movement_diagnostics = []
policy_diagnostics = []
benchmark_results = []

field_stats = defaultdict(
    lambda: {
        "Comparisons": 0,
        "Differences": 0,
        "Monetary_Comparisons": 0,
    }
)

database_before = {}
database_after = {}


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        return list(csv.DictReader(handle))


def write_csv(path, records, fallback=None):

    fields = list(fallback or ["Status"])

    if records:

        fields = list(
            dict.fromkeys(
                key
                for row in records
                for key in row
            )
        )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)


def write_json(path, data):

    with path.open("w", encoding="utf-8") as handle:

        json.dump(
            data,
            handle,
            indent=2,
            default=str
        )


def control(name, expected, actual, critical=False):

    passed = expected == actual

    controls.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed and critical:

        raise RuntimeError(
            f"{name}: expected {expected}; actual {actual}"
        )

    return passed


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    return connection


def records(connection, table):

    return [
        dict(row)
        for row in connection.execute(
            f"SELECT * FROM {quote(table)}"
        )
    ]


def indexed(connection, table, key):

    result = {}

    for row in records(connection, table):

        value = row[key]

        if value is None or value in result:

            raise RuntimeError(
                f"Invalid source key: {table}.{key}: {value}"
            )

        result[value] = row

    return result


def decimal_value(value):

    if value is None:
        return None

    result = Decimal(str(value).strip())

    if not result.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def minor_units(value):

    if value is None:
        return None

    return int(
        (decimal_value(value) * Decimal("100"))
        .quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def parsed_date(value):

    if value is None or not str(value).strip():
        return None

    try:

        return date.fromisoformat(
            str(value).strip()[:10]
        )

    except ValueError:

        return None


def equivalent(expected, actual, monetary=False):

    if expected is None or actual is None:

        return expected is None and actual is None

    if monetary:

        return (
            type(actual) is int
            and expected == actual
        )

    if isinstance(expected, Decimal):

        observed = decimal_value(actual)

        tolerance = max(
            Decimal("0.00000001"),
            abs(expected) * Decimal("0.000000000001")
        )

        return abs(expected - observed) <= tolerance

    if isinstance(expected, float):

        return math.isclose(
            expected,
            float(actual),
            rel_tol=1e-12,
            abs_tol=1e-8
        )

    return expected == actual


def compare(
    view,
    key,
    field,
    expected,
    actual,
    monetary=False
):

    stat = field_stats[(view, field)]

    stat["Comparisons"] += 1

    if monetary:
        stat["Monetary_Comparisons"] += 1

    passed = equivalent(
        expected,
        actual,
        monetary
    )

    if not passed:

        stat["Differences"] += 1

        if len(exceptions) < MAX_EXCEPTION_DETAILS:

            exceptions.append({
                "View": view,
                "Analytical_Key": key,
                "Field": field,
                "Expected": expected,
                "Actual": actual,
                "Monetary": monetary,
                "Status": "FAIL"
            })


def compare_row(view, key, expected, actual):

    for field, value in expected.items():

        compare(
            view,
            key,
            field,
            value,
            actual[field],
            monetary=field.endswith("Minor")
        )


def verify_rows(connection, view, key, expected_rows):

    observed = indexed(connection, view, key)

    control(
        f"{view}: source key coverage",
        set(expected_rows),
        set(observed),
        critical=True
    )

    for identifier, expected in expected_rows.items():

        compare_row(
            view,
            identifier,
            expected,
            observed[identifier]
        )

    return observed


def physical_flag(item):

    return int(
        item.get("ItemType") in {
            "Finished Good",
            "Purchased Material"
        }
    )


# ============================================================
# 4. HISTORICAL EVIDENCE
# ============================================================

def verify_history():

    summary_path = (
        VALIDATION
        / f"{PREVIOUS_RUN}_703_inventory_development_summary.json"
    )

    control(
        "Development summary SHA256",
        EXPECTED_SUMMARY_HASH,
        sha256_file(summary_path),
        critical=True
    )

    with summary_path.open(
        encoding="utf-8-sig"
    ) as handle:

        summary = json.load(handle)

    prerequisites = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "37B",
        "Technical_Development_Passed": True,
        "Ready_For_Script_37C": True,
        "Development_Database_Published": True,
        "Production_Database_Promoted": False,
        "Controls_Failed": 0,
        "Benchmarks_Failed": 0,
        "Source_Data_Modifications": 0,
        "Inventory_SQL_Views_Assessed": EXPECTED_VIEWS,
        "Inventory_Analytical_Rows": EXPECTED_ROWS,
        "Inventory_Analytical_Columns": EXPECTED_COLUMNS,
        "Inventory_Analytical_Cells": EXPECTED_CELLS,
        "Development_Database_SHA256":
            EXPECTED_HASHES["Inventory Development"]
    }

    for field, expected in prerequisites.items():

        control(
            f"Historical prerequisite: {field}",
            expected,
            summary.get(field),
            critical=True
        )

    report_hashes = summary["Report_SHA256"]

    control(
        "Historical report count",
        9,
        len(report_hashes),
        critical=True
    )

    for filename, expected_hash in report_hashes.items():

        path = VALIDATION / f"{PREVIOUS_RUN}_{filename}"

        actual_hash = sha256_file(path)

        passed = control(
            f"Historical report: {filename}",
            expected_hash,
            actual_hash
        )

        evidence.append({
            "Filename": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS" if passed else "FAIL"
        })

        if not passed:

            raise RuntimeError(
                f"Historical evidence changed: {filename}"
            )

    return summary


# ============================================================
# 5. DATABASE PRESERVATION
# ============================================================

def database_hashes():

    result = {}

    for name, path in DATABASES.items():

        if not path.is_file():

            raise FileNotFoundError(path)

        for suffix in ("-wal", "-journal"):

            if Path(str(path) + suffix).exists():

                raise RuntimeError(
                    f"Database sidecar detected: {path}{suffix}"
                )

        result[name] = sha256_file(path)

    return result


def validate_database_baseline(connection):

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    control(
        "Inventory database integrity",
        "ok",
        integrity,
        critical=True
    )

    table_count = connection.execute("""
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
    """).fetchone()[0]

    view_count = connection.execute("""
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
    """).fetchone()[0]

    control(
        "Source and audit tables",
        85,
        table_count,
        critical=True
    )

    control(
        "Total development views",
        97,
        view_count,
        critical=True
    )


# ============================================================
# 6. VIEW INVENTORY AND ANALYTICAL KEYS
# ============================================================

def validate_inventory(connection):

    historical = read_csv(
        VALIDATION
        / f"{PREVIOUS_RUN}_696_inventory_analytical_view_inventory.csv"
    )

    key_report = read_csv(
        VALIDATION
        / f"{PREVIOUS_RUN}_698_inventory_analytical_key_validation.csv"
    )

    key_map = {
        row["View"]: row
        for row in key_report
    }

    actual_views = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_inv_*'
        """)
    }

    control(
        "Inventory view names",
        {row["View"] for row in historical},
        actual_views,
        critical=True
    )

    for row in historical:

        view = row["View"]

        keys = row["Analytical_Key"].split("|")

        control(
            f"{view}: historical key definition",
            row["Analytical_Key"],
            key_map[view]["Analytical_Key"]
        )

        columns = connection.execute(
            f"PRAGMA table_info({quote(view)})"
        ).fetchall()

        key_sql = ", ".join(
            quote(key)
            for key in keys
        )

        seen = set()
        null_keys = 0
        duplicates = 0
        count = 0

        for record in connection.execute(
            f"SELECT {key_sql} FROM {quote(view)}"
        ):

            count += 1

            key = tuple(record)

            if any(value is None for value in key):
                null_keys += 1

            if key in seen:
                duplicates += 1

            seen.add(key)

        cells = count * len(columns)

        control(f"{view}: rows", int(row["Rows"]), count)

        control(
            f"{view}: columns",
            int(row["Columns"]),
            len(columns)
        )

        control(f"{view}: cells", int(row["Cells"]), cells)

        control(f"{view}: null keys", 0, null_keys)

        control(f"{view}: duplicate keys", 0, duplicates)

        inventory.append({
            "View": view,
            "Analytical_Key": "|".join(keys),
            "Rows": count,
            "Columns": len(columns),
            "Cells": cells,
            "Null_Keys": null_keys,
            "Duplicate_Keys": duplicates
        })

        print(f"    {view}: {count:,} rows")

    control("Inventory views", EXPECTED_VIEWS, len(inventory))

    control(
        "Inventory rows",
        EXPECTED_ROWS,
        sum(row["Rows"] for row in inventory)
    )

    control(
        "Inventory columns",
        EXPECTED_COLUMNS,
        sum(row["Columns"] for row in inventory)
    )

    control(
        "Inventory cells",
        EXPECTED_CELLS,
        sum(row["Cells"] for row in inventory)
    )


# ============================================================
# 7. ITEM, WAREHOUSE AND POLICY VALIDATION
# ============================================================

def validate_master_data(connection):

    items = indexed(connection, "Item", "ItemID")

    warehouses = indexed(
        connection,
        "Warehouse",
        "WarehouseID"
    )

    policies = indexed(
        connection,
        "InventoryPolicy",
        "InventoryPolicyID"
    )

    item_fields = [
        "ItemID",
        "ItemCode",
        "ItemName",
        "ItemGroup",
        "ItemType",
        "UnitOfMeasure",
        "SupplyMode",
        "LifecycleStatus",
        "IsActive",
        "ProductionLeadTimeDays"
    ]

    expected_items = {}

    for key, item in items.items():

        expected = {
            field: item[field]
            for field in item_fields
        }

        expected.update({
            "StandardCostMinor":
                minor_units(item["StandardCost"]),

            "ListPriceMinor":
                minor_units(item["ListPrice"]),

            "PhysicalInventoryCandidateFlag":
                physical_flag(item),

            "ServiceItemFlag":
                int(item["ItemType"] == "Service"),

            "CapitalItemFlag":
                int(item["ItemType"] == "Capex")
        })

        expected_items[key] = expected

    verify_rows(
        connection,
        "vw_inv_item",
        "ItemID",
        expected_items
    )

    warehouse_fields = [
        "WarehouseID",
        "WarehouseName",
        "Address",
        "City",
        "State",
        "ManagerID"
    ]

    verify_rows(
        connection,
        "vw_inv_warehouse",
        "WarehouseID",
        {
            key: {
                field: row[field]
                for field in warehouse_fields
            }
            for key, row in warehouses.items()
        }
    )

    expected_policies = {}

    policy_groups = defaultdict(list)

    for key, policy in policies.items():

        item = items.get(policy["ItemID"], {})

        safety = decimal_value(
            policy["SafetyStockQuantity"]
        )

        reorder = decimal_value(
            policy["ReorderPointQuantity"]
        )

        expected = dict(policy)

        expected.update({
            "ItemType": item.get("ItemType"),

            "UnitOfMeasure": item.get("UnitOfMeasure"),

            "PhysicalInventoryCandidateFlag":
                physical_flag(item) if item else None,

            "SafetyStockQuantity": safety,

            "ReorderPointQuantity": reorder,

            "ReorderQuantity":
                decimal_value(policy["ReorderQuantity"]),

            "ReorderBelowSafetyFlag":
                int(
                    reorder is not None
                    and safety is not None
                    and reorder < safety
                )
        })

        expected_policies[key] = expected

        policy_groups[
            (policy["ItemID"], policy["WarehouseID"])
        ].append(policy)

    verify_rows(
        connection,
        "vw_inv_policy",
        "InventoryPolicyID",
        expected_policies
    )

    return items, warehouses, policies, policy_groups


# ============================================================
# 8. FORECAST AND MATERIAL REQUIREMENT VALIDATION
# ============================================================

def validate_forecasts(connection, items):

    forecasts = indexed(
        connection,
        "DemandForecast",
        "DemandForecastID"
    )

    expected_rows = {}

    for key, row in forecasts.items():

        item = items.get(row["ItemID"], {})

        baseline = decimal_value(
            row["BaselineForecastQuantity"]
        )

        forecast = decimal_value(
            row["ForecastQuantity"]
        )

        expected = dict(row)

        expected.update({
            "UnitOfMeasure": item.get("UnitOfMeasure"),

            "ItemType": item.get("ItemType"),

            "PhysicalInventoryCandidateFlag":
                physical_flag(item) if item else None,

            "BaselineForecastQuantity": baseline,

            "ForecastQuantity": forecast,

            "ForecastAdjustmentQuantity":
                forecast - baseline
                if forecast is not None
                and baseline is not None
                else None,

            "ApprovalDateRecordedFlag":
                int(
                    row["ApprovedDate"] is not None
                    and bool(str(row["ApprovedDate"]).strip())
                )
        })

        expected_rows[key] = expected

    verify_rows(
        connection,
        "vw_inv_demand_forecast",
        "DemandForecastID",
        expected_rows
    )

    return forecasts


def validate_material_requirements(connection, items):

    source = indexed(
        connection,
        "MaterialRequirementPlan",
        "MaterialRequirementPlanID"
    )

    expected_rows = {}

    quantity_fields = [
        "GrossRequirementQuantity",
        "ScheduledSupplyQuantity",
        "ProjectedAvailableQuantity",
        "NetRequirementQuantity",
        "RecommendedOrderQuantity"
    ]

    for key, row in source.items():

        expected = dict(row)

        item = items.get(
            row["ComponentItemID"],
            {}
        )

        expected["UnitOfMeasure"] = item.get(
            "UnitOfMeasure"
        )

        for field in quantity_fields:

            expected[field] = decimal_value(
                row[field]
            )

        projected = expected["ProjectedAvailableQuantity"]

        expected["NegativeProjectedAvailabilityFlag"] = int(
            projected is not None and projected < 0
        )

        expected_rows[key] = expected

    verify_rows(
        connection,
        "vw_inv_material_requirement",
        "MaterialRequirementPlanID",
        expected_rows
    )


# ============================================================
# 9. SUPPLY RECOMMENDATIONS AND PROJECTED SHORTAGES
# ============================================================

def validate_recommendations(connection, items):

    source = indexed(
        connection,
        "SupplyPlanRecommendation",
        "SupplyPlanRecommendationID"
    )

    expected_supply = {}
    expected_shortage = {}
    expected_priority = {}

    for key, row in source.items():

        item = items.get(row["ItemID"], {})

        expected = dict(row)

        expected.update({
            "UnitOfMeasure": item.get("UnitOfMeasure"),

            "ItemType": item.get("ItemType"),

            "PhysicalInventoryCandidateFlag":
                physical_flag(item) if item else None,

            "RecordedConvertedFlag":
                int(row["RecommendationStatus"] == "Converted"),

            "ExpediteFlag":
                int(row["PriorityCode"] == "Expedite")
        })

        for field in [
            "GrossRequirementQuantity",
            "ProjectedAvailableQuantity",
            "NetRequirementQuantity",
            "RecommendedOrderQuantity"
        ]:

            expected[field] = decimal_value(row[field])

        expected_supply[key] = expected

        projected = expected["ProjectedAvailableQuantity"]

        requirement = expected["NetRequirementQuantity"]

        shortage = {
            field: expected[field]
            for field in [
                "SupplyPlanRecommendationID",
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
                "BucketWeekStartDate",
                "RecommendationStatus",
                "PhysicalInventoryCandidateFlag",
                "ProjectedAvailableQuantity",
                "NetRequirementQuantity"
            ]
        }

        shortage.update({
            "NegativeProjectedAvailabilityFlag":
                int(projected is not None and projected < 0),

            "PositiveNetRequirementFlag":
                int(requirement is not None and requirement > 0),

            "ProjectedShortageQuantity":
                None if projected is None
                else max(Decimal("0"), -projected)
        })

        expected_shortage[key] = shortage

        priority = {
            field: expected[field]
            for field in [
                "SupplyPlanRecommendationID",
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
                "RecommendationDate",
                "RecommendationType",
                "RecommendationStatus",
                "PriorityCode",
                "RecommendedOrderQuantity",
                "NeedByDate",
                "ReleaseByDate",
                "ExpediteFlag"
            ]
        }

        need = parsed_date(row["NeedByDate"])
        release = parsed_date(row["ReleaseByDate"])

        planned = int(
            row["RecommendationStatus"] == "Planned"
        )

        priority.update({
            "PlannedRecommendationFlag": planned,

            "PlannedExpediteFlag":
                planned * expected["ExpediteFlag"],

            "PlannedReleaseLeadDays":
                (need - release).days
                if need is not None and release is not None
                else None
        })

        expected_priority[key] = priority

    for view, expected in [
        ("vw_inv_supply_recommendation", expected_supply),
        ("vw_inv_projected_shortage", expected_shortage),
        ("vw_inv_replenishment_priority", expected_priority)
    ]:

        verify_rows(
            connection,
            view,
            "SupplyPlanRecommendationID",
            expected
        )

    return expected_supply


# ============================================================
# 10. DOCUMENT CONVERSION VALIDATION
# ============================================================

def validate_conversions(connection, recommendations):

    requisitions = indexed(
        connection,
        "PurchaseRequisition",
        "RequisitionID"
    )

    work_orders = indexed(
        connection,
        "WorkOrder",
        "WorkOrderID"
    )

    requisition_counts = Counter(
        row["SupplyPlanRecommendationID"]
        for row in requisitions.values()
        if row["SupplyPlanRecommendationID"] is not None
    )

    work_order_counts = Counter(
        row["SupplyPlanRecommendationID"]
        for row in work_orders.values()
        if row["SupplyPlanRecommendationID"] is not None
    )

    expected_rows = {}

    for key, row in recommendations.items():

        document_type = row["ConvertedDocumentType"]
        document_id = row["ConvertedDocumentID"]

        document = None

        if document_type == "PurchaseRequisition":

            document = requisitions.get(document_id)

        elif document_type == "WorkOrder":

            document = work_orders.get(document_id)

        typed_match = int(document is not None)

        reverse_match = int(
            document is not None
            and document["SupplyPlanRecommendationID"] == key
        )

        converted = row["RecordedConvertedFlag"]

        expected = {
            field: row[field]
            for field in [
                "SupplyPlanRecommendationID",
                "ItemID",
                "WarehouseID",
                "RecommendationType",
                "RecommendationStatus",
                "ConvertedDocumentType",
                "ConvertedDocumentID",
                "RecordedConvertedFlag"
            ]
        }

        expected.update({
            "TypedDocumentMatchFlag": typed_match,

            "ReverseReferenceMatchFlag": reverse_match,

            "LinkedRequisitionRecords":
                requisition_counts[key],

            "LinkedWorkOrderRecords":
                work_order_counts[key],

            "TechnicallyLinkedConversionFlag":
                converted * reverse_match
        })

        expected_rows[key] = expected

    verify_rows(
        connection,
        "vw_inv_recommendation_conversion",
        "SupplyPlanRecommendationID",
        expected_rows
    )

    return expected_rows


# ============================================================
# 11. INDEPENDENT WAREHOUSE MOVEMENT VALIDATION
# ============================================================

MOVEMENT_SPECS = [

    (
        "vw_inv_goods_receipt_line",
        "GoodsReceipt",
        "GoodsReceiptLine",
        "GoodsReceiptID",
        "GoodsReceiptLineID",
        "ReceiptDate",
        "QuantityReceived",
        "ExtendedStandardCost",
        "PURCHASE_RECEIPT",
        "INBOUND",
        {"Received", "Partially Received"},
        29597
    ),

    (
        "vw_inv_production_receipt",
        "ProductionCompletion",
        "ProductionCompletionLine",
        "ProductionCompletionID",
        "ProductionCompletionLineID",
        "CompletionDate",
        "QuantityCompleted",
        "ExtendedStandardTotalCost",
        "PRODUCTION_RECEIPT",
        "INBOUND",
        {"Completed"},
        17352
    ),

    (
        "vw_inv_material_issue",
        "MaterialIssue",
        "MaterialIssueLine",
        "MaterialIssueID",
        "MaterialIssueLineID",
        "IssueDate",
        "QuantityIssued",
        "ExtendedStandardCost",
        "MATERIAL_ISSUE",
        "OUTBOUND",
        {"Issued"},
        70126
    ),

    (
        "vw_inv_shipment",
        "Shipment",
        "ShipmentLine",
        "ShipmentID",
        "ShipmentLineID",
        "ShipmentDate",
        "QuantityShipped",
        "ExtendedStandardCost",
        "CUSTOMER_SHIPMENT",
        "OUTBOUND",
        {"Delivered", "In Transit"},
        27503
    ),

    (
        "vw_inv_sales_return",
        "SalesReturn",
        "SalesReturnLine",
        "SalesReturnID",
        "SalesReturnLineID",
        "ReturnDate",
        "QuantityReturned",
        "ExtendedStandardCost",
        "CUSTOMER_RETURN",
        "RETURN_UNCONFIRMED",
        {"Credited", "Refunded"},
        637
    )
]


def validate_movements(connection, items, warehouses):

    unified = {}

    for spec in MOVEMENT_SPECS:

        (
            view,
            header_table,
            line_table,
            header_key,
            line_key,
            date_field,
            quantity_field,
            cost_field,
            movement_type,
            direction,
            eligible_statuses,
            expected_count
        ) = spec

        headers = indexed(
            connection,
            header_table,
            header_key
        )

        lines = indexed(
            connection,
            line_table,
            line_key
        )

        control(
            f"{line_table}: source rows",
            expected_count,
            len(lines)
        )

        expected_rows = {}

        for key, line in lines.items():

            header = headers.get(
                line[header_key],
                {}
            )

            item = items.get(
                line["ItemID"],
                {}
            )

            movement_date = header.get(date_field)

            warehouse_id = header.get("WarehouseID")

            quantity = decimal_value(
                line[quantity_field]
            )

            physical = physical_flag(item) if item else None

            reasons = []

            if not header:
                reasons.append("Missing source header")

            if header.get("Status") not in eligible_statuses:
                reasons.append("Status outside proposed eligibility")

            if warehouse_id not in warehouses:
                reasons.append("Missing warehouse match")

            if not item:
                reasons.append("Missing item match")

            if physical != 1:
                reasons.append("Nonphysical item classification")

            if item.get("UnitOfMeasure") is None:
                reasons.append("Missing unit of measure")

            if quantity is None:
                reasons.append("Missing quantity")

            if parsed_date(movement_date) is None:
                reasons.append("Missing or invalid movement date")

            eligible = int(not reasons)

            expected = {
                "SourceLineID": key,

                "SourceHeaderID": header.get(header_key),

                "MovementType": movement_type,

                "MovementDirection": direction,

                "MovementDate": movement_date,

                "MovementMonth":
                    str(movement_date)[:7]
                    if movement_date is not None
                    else None,

                "WarehouseID": warehouse_id,

                "ItemID": line["ItemID"],

                "ItemType": item.get("ItemType"),

                "UnitOfMeasure": item.get("UnitOfMeasure"),

                "PhysicalInventoryCandidateFlag": physical,

                "SourceStatus": header.get("Status"),

                "RecordedQuantity": quantity,

                "RecordedStandardCostMinor":
                    minor_units(line[cost_field]),

                "ProposedMovementEligibleFlag": eligible,

                "ReturnDispositionUnconfirmedFlag":
                    int(movement_type == "CUSTOMER_RETURN")
            }

            expected_rows[key] = expected

            if not eligible:

                movement_diagnostics.append({
                    "Source_Table": line_table,
                    "Source_Line_ID": key,
                    "Movement_Type": movement_type,
                    "Item_ID": line["ItemID"],
                    "Warehouse_ID": warehouse_id,
                    "Source_Status": header.get("Status"),
                    "Recorded_Quantity": quantity,
                    "Exclusion_Reasons": " | ".join(reasons),
                    "Business_Error_Confirmed": False
                })

            event_id = f"{movement_type}:{key}"

            event = dict(expected)

            event.update({
                "MovementEventID": event_id,

                "ProposedInboundQuantity":
                    quantity
                    if eligible and direction == "INBOUND"
                    else Decimal("0"),

                "ProposedOutboundQuantity":
                    quantity
                    if eligible and direction == "OUTBOUND"
                    else Decimal("0"),

                "RecordedReturnQuantity":
                    quantity
                    if eligible and direction == "RETURN_UNCONFIRMED"
                    else Decimal("0")
            })

            if event_id in unified:

                raise RuntimeError(
                    f"Duplicate movement event: {event_id}"
                )

            unified[event_id] = event

        verify_rows(
            connection,
            view,
            "SourceLineID",
            expected_rows
        )

        print(
            f"    {movement_type}: "
            f"{len(expected_rows):,} records"
        )

    verify_rows(
        connection,
        "vw_inv_recorded_movement",
        "MovementEventID",
        unified
    )

    control(
        "Unified recorded movement rows",
        EXPECTED_MOVEMENTS,
        len(unified)
    )

    control(
        "Proposed eligible movements",
        EXPECTED_ELIGIBLE_MOVEMENTS,
        sum(
            row["ProposedMovementEligibleFlag"]
            for row in unified.values()
        )
    )

    control(
        "Ineligible movement records explained",
        6,
        len(movement_diagnostics)
    )

    return unified


# ============================================================
# 12. DATE-EFFECTIVE POLICY MATCHING
# ============================================================

def validate_policy_risk(
    connection,
    recommendations,
    policy_groups
):

    expected_rows = {}

    for key, row in recommendations.items():

        bucket_date = parsed_date(
            row["BucketWeekStartDate"]
        )

        group = policy_groups.get(
            (row["ItemID"], row["WarehouseID"]),
            []
        )

        matches = []

        for policy in group:

            start = parsed_date(
                policy["EffectiveStartDate"]
            )

            raw_end = policy["EffectiveEndDate"]

            end = parsed_date(raw_end)

            open_ended = (
                raw_end is None
                or not str(raw_end).strip()
            )

            if (
                bucket_date is not None
                and start is not None
                and bucket_date >= start
                and (
                    open_ended
                    or (
                        end is not None
                        and bucket_date <= end
                    )
                )
            ):

                matches.append(policy)

        control(
            f"Policy match multiplicity: {key}",
            True,
            len(matches) <= 1
        )

        if len(matches) > 1:

            raise RuntimeError(
                f"Multiple effective policies: {key}"
            )

        policy = matches[0] if matches else {}

        projected = row["ProjectedAvailableQuantity"]

        safety = decimal_value(
            policy.get("SafetyStockQuantity")
        )

        reorder = decimal_value(
            policy.get("ReorderPointQuantity")
        )

        expected = {
            field: row[field]
            for field in [
                "SupplyPlanRecommendationID",
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
                "BucketWeekStartDate",
                "RecommendationStatus",
                "ProjectedAvailableQuantity"
            ]
        }

        expected.update({
            "InventoryPolicyID":
                policy.get("InventoryPolicyID"),

            "SafetyStockQuantity": safety,

            "ReorderPointQuantity": reorder,

            "EffectivePolicyMatchFlag":
                int(bool(policy)),

            "ProjectedBelowSafetyStockFlag":
                int(projected < safety)
                if policy
                and projected is not None
                and safety is not None
                else None,

            "ProjectedBelowReorderPointFlag":
                int(projected < reorder)
                if policy
                and projected is not None
                and reorder is not None
                else None
        })

        expected_rows[key] = expected

        if not policy:

            if bucket_date is None:

                reason = "Invalid planning bucket date"

            elif not group:

                reason = "No item-warehouse policy"

            else:

                reason = "No date-effective policy"

            policy_diagnostics.append({
                "Recommendation_ID": key,
                "Item_ID": row["ItemID"],
                "Warehouse_ID": row["WarehouseID"],
                "Planning_Bucket": row["BucketWeekStartDate"],
                "Available_Policy_Records": len(group),
                "Diagnostic_Type": "UNMATCHED_POLICY",
                "Reason": reason,
                "Business_Error_Confirmed": False
            })

        elif policy.get("IsActive") != 1:

            policy_diagnostics.append({
                "Recommendation_ID": key,
                "Item_ID": row["ItemID"],
                "Warehouse_ID": row["WarehouseID"],
                "Planning_Bucket": row["BucketWeekStartDate"],
                "Available_Policy_Records": len(group),
                "Diagnostic_Type": "INACTIVE_POLICY_MATCH",
                "Reason":
                    "Date-effective match without active-status filter",
                "Business_Error_Confirmed": False
            })

    verify_rows(
        connection,
        "vw_inv_policy_risk",
        "SupplyPlanRecommendationID",
        expected_rows
    )

    control(
        "Recommendations without effective policy",
        EXPECTED_UNMATCHED_POLICIES,
        sum(
            row["EffectivePolicyMatchFlag"] == 0
            for row in expected_rows.values()
        )
    )

    return expected_rows


# ============================================================
# 13. GOODS RECEIPT HEADER VALIDATION
# ============================================================

def validate_receipt_headers(connection):

    source = indexed(
        connection,
        "GoodsReceipt",
        "GoodsReceiptID"
    )

    expected_rows = {}

    fields = [
        "GoodsReceiptID",
        "ReceiptNumber",
        "ReceiptDate",
        "PurchaseOrderID",
        "WarehouseID",
        "ReceivedByEmployeeID",
        "Status"
    ]

    for key, row in source.items():

        expected = {
            field: row[field]
            for field in fields
        }

        expected["ProposedMovementEligibleFlag"] = int(
            row["Status"] in {
                "Received",
                "Partially Received"
            }
        )

        expected_rows[key] = expected

    verify_rows(
        connection,
        "vw_inv_goods_receipt",
        "GoodsReceiptID",
        expected_rows
    )


# ============================================================
# 14. INDEPENDENT BENCHMARKS AND DIAGNOSTICS
# ============================================================

def validate_benchmarks(
    connection,
    items,
    warehouses,
    policies,
    forecasts,
    recommendations,
    conversions,
    movements,
    policy_risk
):

    historical = read_csv(
        VALIDATION
        / f"{PREVIOUS_RUN}_699_inventory_development_benchmarks.csv"
    )

    movement_counts = Counter(
        row["MovementType"]
        for row in movements.values()
    )

    actual = {
        "Item master records": len(items),

        "Warehouse records": len(warehouses),

        "Inventory policy records": len(policies),

        "Candidate item-warehouse combinations":
            len(items) * len(warehouses),

        "Active policy records":
            sum(row["IsActive"] == 1 for row in policies.values()),

        "Preserved missing list prices":
            sum(row["ListPrice"] is None for row in items.values()),

        "Forecast detail records": len(forecasts),

        "Current weekly forecast groups":
            len({
                (
                    row["ItemID"],
                    row["WarehouseID"],
                    row["ForecastWeekStartDate"],
                    items.get(row["ItemID"], {}).get("UnitOfMeasure")
                )
                for row in forecasts.values()
                if row["IsCurrent"] == 1
            }),

        "Material requirement records":
            connection.execute(
                "SELECT COUNT(*) FROM MaterialRequirementPlan"
            ).fetchone()[0],

        "Supply recommendation records":
            len(recommendations),

        "Projected shortage assessment records":
            len(recommendations),

        "Replenishment priority records":
            len(recommendations),

        "Conversion assessment records":
            len(conversions),

        "Recorded converted recommendations":
            sum(
                row["RecordedConvertedFlag"]
                for row in recommendations.values()
            ),

        "Recorded expedite recommendations":
            sum(
                row["ExpediteFlag"]
                for row in recommendations.values()
            ),

        "Goods receipt headers":
            connection.execute(
                "SELECT COUNT(*) FROM GoodsReceipt"
            ).fetchone()[0],

        "Purchase receipt lines":
            movement_counts["PURCHASE_RECEIPT"],

        "Production receipt lines":
            movement_counts["PRODUCTION_RECEIPT"],

        "Material issue lines":
            movement_counts["MATERIAL_ISSUE"],

        "Customer shipment lines":
            movement_counts["CUSTOMER_SHIPMENT"],

        "Customer return lines":
            movement_counts["CUSTOMER_RETURN"],

        "Unified recorded movement lines":
            len(movements),

        "Policy risk assessment records":
            len(policy_risk),

        "Warehouse performance records":
            len(warehouses),

        "Item performance records":
            len(items),

        "Returns incorrectly classified as inbound":
            sum(
                row["MovementType"] == "CUSTOMER_RETURN"
                and row["ProposedInboundQuantity"] != 0
                for row in movements.values()
            ),

        "Nonphysical items included as eligible movements":
            sum(
                row["PhysicalInventoryCandidateFlag"] != 1
                and row["ProposedMovementEligibleFlag"] == 1
                for row in movements.values()
            ),

        "Negative projected shortage magnitude":
            sum(
                max(
                    Decimal("0"),
                    -row["ProjectedAvailableQuantity"]
                ) < 0
                for row in recommendations.values()
                if row["ProjectedAvailableQuantity"] is not None
            ),

        "Typed document matches":
            sum(
                row["TypedDocumentMatchFlag"]
                for row in conversions.values()
            ),

        "Reverse reference matches":
            sum(
                row["ReverseReferenceMatchFlag"]
                for row in conversions.values()
            ),

        "Technically linked conversions":
            sum(
                row["TechnicallyLinkedConversionFlag"]
                for row in conversions.values()
            ),

        "Converted recommendations without technical linkage":
            sum(
                row["RecordedConvertedFlag"] == 1
                and row["TechnicallyLinkedConversionFlag"] == 0
                for row in conversions.values()
            ),

        "Recommendations without effective policy":
            sum(
                row["EffectivePolicyMatchFlag"] == 0
                for row in policy_risk.values()
            ),

        "Proposed eligible movement lines":
            sum(
                row["ProposedMovementEligibleFlag"]
                for row in movements.values()
            )
    }

    for row in historical:

        name = row["Benchmark"]

        expected = int(row["Actual"])

        if name not in actual:

            benchmark_results.append({
                "Benchmark": name,
                "Historical_Value": expected,
                "Independent_Value": None,
                "Status": "DEFERRED_TO_37C2"
            })

            continue

        observed = actual[name]

        passed = control(
            f"Independent benchmark: {name}",
            expected,
            observed
        )

        benchmark_results.append({
            "Benchmark": name,
            "Historical_Value": expected,
            "Independent_Value": observed,
            "Status": "PASS" if passed else "FAIL"
        })

    control(
        "Historical benchmark and diagnostic records",
        41,
        len(historical)
    )


# ============================================================
# 15. MAIN EXECUTION
# ============================================================

def main():

    started = time.perf_counter()

    ARCHIVE.mkdir(parents=True, exist_ok=False)

    connection = None
    execution_error = None

    technical_passed = False

    print("=" * 75)
    print("INVENTORY INDEPENDENT SOURCE VALIDATION")
    print("=" * 75)
    print(f"Script: {SCRIPT}")
    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")

    try:

        print("\n[1/12] Verifying historical development evidence")

        verify_history()

        print("\n[2/12] Verifying six database fingerprints")

        database_before.update(database_hashes())

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: baseline SHA256",
                expected,
                database_before[name],
                critical=True
            )

        print("\n[3/12] Opening read-only development database")

        connection = readonly_connection(
            DATABASES["Inventory Development"]
        )

        validate_database_baseline(connection)

        print("\n[4/12] Validating inventory views and keys")

        validate_inventory(connection)

        print("\n[5/12] Validating master data and inventory policies")

        (
            items,
            warehouses,
            policies,
            policy_groups
        ) = validate_master_data(connection)

        print("\n[6/12] Validating forecasts and material requirements")

        forecasts = validate_forecasts(
            connection,
            items
        )

        validate_material_requirements(
            connection,
            items
        )

        print("\n[7/12] Validating supply planning and shortages")

        recommendations = validate_recommendations(
            connection,
            items
        )

        print("\n[8/12] Validating recommendation conversions")

        conversions = validate_conversions(
            connection,
            recommendations
        )

        print("\n[9/12] Validating recorded warehouse movements")

        validate_receipt_headers(connection)

        movements = validate_movements(
            connection,
            items,
            warehouses
        )

        print("\n[10/12] Validating date-effective policy matching")

        policy_risk = validate_policy_risk(
            connection,
            recommendations,
            policy_groups
        )

        print("\n[11/12] Validating benchmarks and field comparisons")

        validate_benchmarks(
            connection,
            items,
            warehouses,
            policies,
            forecasts,
            recommendations,
            conversions,
            movements,
            policy_risk
        )

        for (view, field), stat in sorted(field_stats.items()):

            reconciliation.append({
                "View": view,
                "Field": field,
                **stat,
                "Status":
                    "PASS" if stat["Differences"] == 0 else "FAIL"
            })

            control(
                f"{view}.{field}: independent differences",
                0,
                stat["Differences"]
            )

        control(
            "Independent field coverage present",
            True,
            len(reconciliation) > 0
        )

        control(
            "Independent monetary comparisons present",
            True,
            sum(
                row["Monetary_Comparisons"]
                for row in reconciliation
            ) > 0
        )

    except Exception as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        traceback.print_exc()

        control(
            "Execution completed without error",
            True,
            False
        )

    finally:

        if connection is not None:

            connection.close()

    # Database preservation is assessed even after a failure.

    print("\n[12/12] Verifying database preservation and saving evidence")

    try:

        database_after.update(database_hashes())

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: final SHA256",
                expected,
                database_after[name]
            )

    except Exception as error:

        execution_error = (
            execution_error
            or f"{type(error).__name__}: {error}"
        )

        control(
            "Final database hash verification",
            True,
            False
        )

    unchanged = (
        len(database_before) == 6
        and database_before == database_after
        and database_after == EXPECTED_HASHES
    )

    control(
        "All six databases unchanged",
        True,
        unchanged
    )

    # Preserve partial field evidence after execution errors.

    if not reconciliation:

        for (view, field), stat in sorted(field_stats.items()):

            reconciliation.append({
                "View": view,
                "Field": field,
                **stat,
                "Status":
                    "PASS" if stat["Differences"] == 0 else "FAIL"
            })

    comparisons = sum(
        row["Comparisons"]
        for row in reconciliation
    )

    differences = sum(
        row["Differences"]
        for row in reconciliation
    )

    monetary_comparisons = sum(
        row["Monetary_Comparisons"]
        for row in reconciliation
    )

    monetary_differences = sum(
        row["Differences"]
        for row in reconciliation
        if row["Monetary_Comparisons"] > 0
    )

    passed_controls = sum(
        row["Status"] == "PASS"
        for row in controls
    )

    failed_controls = len(controls) - passed_controls

    technical_passed = (
        execution_error is None
        and failed_controls == 0
        and differences == 0
        and unchanged
        and comparisons > 0
        and monetary_comparisons > 0
    )

    # ========================================================
    # 16. REPORT GENERATION
    # ========================================================

    reports = {
        "704_inventory_independent_evidence.csv":
            evidence,

        "705_inventory_independent_view_inventory.csv":
            inventory,

        "706_inventory_source_reconciliation.csv":
            reconciliation,

        "707_inventory_source_exceptions.csv":
            exceptions,

        "708_inventory_movement_eligibility_diagnostics.csv":
            movement_diagnostics,

        "709_inventory_effective_policy_diagnostics.csv":
            policy_diagnostics,

        "710_inventory_independent_benchmarks.csv":
            benchmark_results,

        "711_inventory_independent_source_controls.csv":
            controls
    }

    for filename, rows in reports.items():

        write_csv(
            ARCHIVE / filename,
            rows
        )

    report_hashes = {
        filename: sha256_file(ARCHIVE / filename)
        for filename in reports
    }

    summary = {
        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": VERSION,

        "Previous_Development_Run_ID": PREVIOUS_RUN,

        "Previous_Development_Summary_SHA256":
            EXPECTED_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            sum(row["Status"] == "PASS" for row in evidence),

        "Inventory_Views_Assessed":
            len(inventory),

        "Inventory_Rows_Assessed":
            sum(row["Rows"] for row in inventory),

        "Inventory_Columns_Assessed":
            sum(row["Columns"] for row in inventory),

        "Inventory_Cells_In_View_Inventory":
            sum(row["Cells"] for row in inventory),

        "Independently_Reconciled_Views":
            len({
                row["View"]
                for row in reconciliation
            }),

        "Independently_Reconciled_Fields":
            len(reconciliation),

        "Independent_Cell_Comparisons":
            comparisons,

        "Independent_Cell_Differences":
            differences,

        "Monetary_Fields_Reconciled":
            sum(
                row["Monetary_Comparisons"] > 0
                for row in reconciliation
            ),

        "Monetary_Cell_Comparisons":
            monetary_comparisons,

        "Monetary_Cell_Differences":
            monetary_differences,

        "Movement_Exclusions_Explained":
            len(movement_diagnostics),

        "Unmatched_Effective_Policies":
            sum(
                row["Diagnostic_Type"] == "UNMATCHED_POLICY"
                for row in policy_diagnostics
            ),

        "Inactive_Effective_Policy_Matches":
            sum(
                row["Diagnostic_Type"] == "INACTIVE_POLICY_MATCH"
                for row in policy_diagnostics
            ),

        "Benchmarks_And_Diagnostics_Passed":
            sum(
                row["Status"] == "PASS"
                for row in benchmark_results
            ),

        "Benchmarks_Deferred_To_37C2":
            sum(
                row["Status"] == "DEFERRED_TO_37C2"
                for row in benchmark_results
            ),

        "Controls_Assessed": len(controls),

        "Controls_Passed": passed_controls,

        "Controls_Failed": failed_controls,

        "Database_SHA256_Before": database_before,

        "Database_SHA256_After": database_after,

        "All_Databases_Unchanged": unchanged,

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "Tested_Monetary_Fields_Passed":
            technical_passed and monetary_differences == 0,

        "Full_Monetary_Precision_Certified": False,

        "Full_Independent_Column_Coverage": False,

        "Aggregation_Certified": False,

        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,

        "Inventory_Valuation_Approved": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Technical_Source_Validation_Passed":
            technical_passed,

        "Ready_For_Script_37C2":
            technical_passed,

        "Ready_For_Script_37D": False,

        "Production_Database_Promoted": False,

        "Execution_Error": execution_error,

        "Execution_Time_Seconds":
            round(time.perf_counter() - started, 2),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes
    }

    summary_filename = (
        "712_inventory_independent_source_summary.json"
    )

    write_json(
        ARCHIVE / summary_filename,
        summary
    )

    # Publish only successful validation evidence.

    if technical_passed:

        published = []

        try:

            VALIDATION.mkdir(
                parents=True,
                exist_ok=True
            )

            for filename in [
                *reports.keys(),
                summary_filename
            ]:

                source = ARCHIVE / filename

                destination = (
                    VALIDATION
                    / f"{RUN_ID}_{filename}"
                )

                with destination.open("xb") as handle:

                    published.append(destination)

                    handle.write(source.read_bytes())

                if sha256_file(source) != sha256_file(destination):

                    raise RuntimeError(
                        f"Publication hash mismatch: {filename}"
                    )

        except Exception as error:

            for path in published:

                path.unlink(missing_ok=True)

            technical_passed = False

            summary["Technical_Source_Validation_Passed"] = False

            summary["Tested_Monetary_Fields_Passed"] = False

            summary["Ready_For_Script_37C2"] = False

            summary["Execution_Error"] = (
                f"Evidence publication failed: {error}"
            )

            write_json(
                ARCHIVE / summary_filename,
                summary
            )

    print("\n" + "=" * 75)
    print("INVENTORY INDEPENDENT SOURCE VALIDATION COMPLETION")
    print("=" * 75)

    print(f"Run ID: {RUN_ID}")

    print(f"Historical evidence files: {len(evidence):,}")

    print(f"Inventory views: {len(inventory):,}")

    print(
        "Inventory rows: "
        f"{summary['Inventory_Rows_Assessed']:,}"
    )

    print(
        "Inventory columns: "
        f"{summary['Inventory_Columns_Assessed']:,}"
    )

    print(
        "Independently reconciled views: "
        f"{summary['Independently_Reconciled_Views']:,}"
    )

    print(
        "Independently reconciled fields: "
        f"{len(reconciliation):,}"
    )

    print(f"Independent cell comparisons: {comparisons:,}")

    print(f"Independent cell differences: {differences:,}")

    print(f"Monetary comparisons: {monetary_comparisons:,}")

    print(f"Monetary differences: {monetary_differences:,}")

    print(
        "Movement exclusions explained: "
        f"{len(movement_diagnostics):,}"
    )

    print(
        "Unmatched effective policies: "
        f"{summary['Unmatched_Effective_Policies']:,}"
    )

    print(
        "Inactive effective policy matches: "
        f"{summary['Inactive_Effective_Policy_Matches']:,}"
    )

    print(f"Controls assessed: {len(controls):,}")

    print(f"Controls passed: {passed_controls:,}")

    print(f"Controls failed: {failed_controls:,}")

    print(f"All databases unchanged: {unchanged}")

    print("Source data modifications: 0")

    print("Business KPIs certified: 0")

    print(f"Technical source validation passed: {technical_passed}")

    print(f"Ready for Script 37C2: {technical_passed}")

    print("Ready for Script 37D: False")

    print(
        "Execution time: "
        f"{summary['Execution_Time_Seconds']} seconds"
    )

    print(f"Execution error: {summary['Execution_Error']}")

    print(f"Archive: {ARCHIVE}")

    print("=" * 75)

    print("\nFINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            default=str
        )
    )

    return 0 if technical_passed else 1


if __name__ == "__main__":

    raise SystemExit(main())
