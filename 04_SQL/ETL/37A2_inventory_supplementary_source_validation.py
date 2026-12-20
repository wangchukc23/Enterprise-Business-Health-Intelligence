
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Script 37A2
Inventory Supplementary Source Validation
Version 1.0

Purpose:
    Validate inventory-related source quantities, monetary values,
    analytical keys, relationships and planning feasibility.

Database access:
    READ ONLY

No source data, SQL definitions or production databases are modified.
"""

import csv
import hashlib
import json
import re
import sqlite3
import time
import traceback

from collections import Counter
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from pathlib import Path

# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "37A2"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DATABASE_ROOT = SQL_ROOT / "Database"
DEVELOPMENT_ROOT = DATABASE_ROOT / "Development"
VALIDATION_ROOT = SQL_ROOT / "Validation"

PREVIOUS_RUN = "20261212_060247_287814"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DATABASE_ROOT
    / "Backups"
    / "Inventory_Supplementary_Validation_Runs"
    / RUN_ID
)

DATABASES = {
    "Production":
        DATABASE_ROOT / "enterprise_business_health.db",

    "Finance Development":
        DEVELOPMENT_ROOT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT_ROOT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT_ROOT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT_ROOT / "enterprise_business_health_manufacturing_dev.db",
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
}

EXPECTED_TABLES = 85
EXPECTED_VIEWS = 72

MAX_EXCEPTION_DETAILS = 10000

CONTROLS = []
EVIDENCE = []
NUMERIC_PROFILES = []
NUMERIC_EXCEPTIONS = []
RELATIONSHIPS = []
GRAINS = []
DATE_PROFILES = []
STATUS_PROFILES = []
POLICY_PROFILES = []
FORECAST_PROFILES = []
CONVERSION_PROFILES = []
MOVEMENT_PROFILES = []
FEASIBILITY = []

NUMERIC_PATTERN = re.compile(
    r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?$"
)

# ============================================================
# 2. SOURCE NUMERICAL FIELD REGISTRY
# ============================================================

NUMERIC_FIELDS = {
    "Item": {
        "StandardCost": "MONETARY_RATE",
        "ListPrice": "MONETARY_RATE",
        "ProductionLeadTimeDays": "DURATION",
        "StandardLaborHoursPerUnit": "HOURS",
        "StandardDirectLaborCost": "MONETARY_RATE",
        "StandardVariableOverheadCost": "MONETARY_RATE",
        "StandardFixedOverheadCost": "MONETARY_RATE",
        "StandardConversionCost": "MONETARY_RATE",
    },

    "InventoryPolicy": {
        "SafetyStockQuantity": "QUANTITY",
        "ReorderPointQuantity": "QUANTITY",
        "ReorderQuantity": "QUANTITY",
        "TargetDaysSupply": "DURATION",
        "PlanningLeadTimeDays": "DURATION",
    },

    "DemandForecast": {
        "BaselineForecastQuantity": "QUANTITY",
        "ForecastQuantity": "QUANTITY",
    },

    "MaterialRequirementPlan": {
        "GrossRequirementQuantity": "QUANTITY",
        "ScheduledSupplyQuantity": "QUANTITY",
        "ProjectedAvailableQuantity": "PROJECTED_BALANCE",
        "NetRequirementQuantity": "QUANTITY",
        "RecommendedOrderQuantity": "QUANTITY",
    },

    "SupplyPlanRecommendation": {
        "GrossRequirementQuantity": "QUANTITY",
        "ProjectedAvailableQuantity": "PROJECTED_BALANCE",
        "NetRequirementQuantity": "QUANTITY",
        "RecommendedOrderQuantity": "QUANTITY",
    },

    "GoodsReceiptLine": {
        "QuantityReceived": "QUANTITY",
        "ExtendedStandardCost": "MONETARY_AMOUNT",
    },

    "MaterialIssueLine": {
        "QuantityIssued": "QUANTITY",
        "ExtendedStandardCost": "MONETARY_AMOUNT",
    },

    "ProductionCompletionLine": {
        "QuantityCompleted": "QUANTITY",
        "ExtendedStandardMaterialCost": "MONETARY_AMOUNT",
        "ExtendedStandardDirectLaborCost": "MONETARY_AMOUNT",
        "ExtendedStandardVariableOverheadCost": "MONETARY_AMOUNT",
        "ExtendedStandardFixedOverheadCost": "MONETARY_AMOUNT",
        "ExtendedStandardConversionCost": "MONETARY_AMOUNT",
        "ExtendedStandardTotalCost": "MONETARY_AMOUNT",
    },

    "ShipmentLine": {
        "QuantityShipped": "QUANTITY",
        "ExtendedStandardCost": "MONETARY_AMOUNT",
    },

    "SalesReturnLine": {
        "QuantityReturned": "QUANTITY",
        "ExtendedStandardCost": "MONETARY_AMOUNT",
    },

    "PurchaseOrderLine": {
        "Quantity": "QUANTITY",
        "UnitCost": "MONETARY_RATE",
        "LineTotal": "MONETARY_AMOUNT",
    },

    "SalesOrderLine": {
        "Quantity": "QUANTITY",
    },

    "PurchaseRequisition": {
        "Quantity": "QUANTITY",
        "EstimatedUnitCost": "MONETARY_RATE",
    },

    "WorkOrder": {
        "PlannedQuantity": "QUANTITY",
    },
}

# ============================================================
# 3. SOURCE PRIMARY KEY REGISTRY
# ============================================================

PRIMARY_KEYS = {
    "Item": "ItemID",
    "Warehouse": "WarehouseID",
    "InventoryPolicy": "InventoryPolicyID",
    "DemandForecast": "DemandForecastID",
    "MaterialRequirementPlan": "MaterialRequirementPlanID",
    "SupplyPlanRecommendation": "SupplyPlanRecommendationID",
    "GoodsReceipt": "GoodsReceiptID",
    "GoodsReceiptLine": "GoodsReceiptLineID",
    "MaterialIssue": "MaterialIssueID",
    "MaterialIssueLine": "MaterialIssueLineID",
    "ProductionCompletion": "ProductionCompletionID",
    "ProductionCompletionLine": "ProductionCompletionLineID",
    "Shipment": "ShipmentID",
    "ShipmentLine": "ShipmentLineID",
    "SalesReturn": "SalesReturnID",
    "SalesReturnLine": "SalesReturnLineID",
    "PurchaseOrder": "PurchaseOrderID",
    "PurchaseOrderLine": "POLineID",
    "SalesOrder": "SalesOrderID",
    "SalesOrderLine": "SalesOrderLineID",
    "PurchaseRequisition": "RequisitionID",
    "WorkOrder": "WorkOrderID",
}

# ============================================================
# 4. RELATIONSHIP REGISTRY
# ============================================================

RELATIONSHIP_REGISTRY = [

    ("InventoryPolicy", "ItemID", "Item", "ItemID"),
    ("InventoryPolicy", "WarehouseID", "Warehouse", "WarehouseID"),

    ("DemandForecast", "ItemID", "Item", "ItemID"),
    ("DemandForecast", "WarehouseID", "Warehouse", "WarehouseID"),

    ("MaterialRequirementPlan", "ParentItemID", "Item", "ItemID"),
    ("MaterialRequirementPlan", "ComponentItemID", "Item", "ItemID"),
    ("MaterialRequirementPlan", "WarehouseID", "Warehouse", "WarehouseID"),

    (
        "MaterialRequirementPlan",
        "SupplyPlanRecommendationID",
        "SupplyPlanRecommendation",
        "SupplyPlanRecommendationID",
    ),

    ("SupplyPlanRecommendation", "ItemID", "Item", "ItemID"),
    ("SupplyPlanRecommendation", "WarehouseID", "Warehouse", "WarehouseID"),

    ("GoodsReceipt", "WarehouseID", "Warehouse", "WarehouseID"),
    ("GoodsReceipt", "PurchaseOrderID", "PurchaseOrder", "PurchaseOrderID"),

    ("GoodsReceiptLine", "GoodsReceiptID", "GoodsReceipt", "GoodsReceiptID"),
    ("GoodsReceiptLine", "ItemID", "Item", "ItemID"),
    ("GoodsReceiptLine", "POLineID", "PurchaseOrderLine", "POLineID"),

    ("MaterialIssue", "WarehouseID", "Warehouse", "WarehouseID"),
    ("MaterialIssue", "WorkOrderID", "WorkOrder", "WorkOrderID"),

    ("MaterialIssueLine", "MaterialIssueID", "MaterialIssue", "MaterialIssueID"),
    ("MaterialIssueLine", "ItemID", "Item", "ItemID"),

    ("ProductionCompletion", "WarehouseID", "Warehouse", "WarehouseID"),
    ("ProductionCompletion", "WorkOrderID", "WorkOrder", "WorkOrderID"),

    (
        "ProductionCompletionLine",
        "ProductionCompletionID",
        "ProductionCompletion",
        "ProductionCompletionID",
    ),

    ("ProductionCompletionLine", "ItemID", "Item", "ItemID"),

    ("Shipment", "WarehouseID", "Warehouse", "WarehouseID"),
    ("Shipment", "SalesOrderID", "SalesOrder", "SalesOrderID"),

    ("ShipmentLine", "ShipmentID", "Shipment", "ShipmentID"),
    ("ShipmentLine", "ItemID", "Item", "ItemID"),
    ("ShipmentLine", "SalesOrderLineID", "SalesOrderLine", "SalesOrderLineID"),

    ("SalesReturn", "WarehouseID", "Warehouse", "WarehouseID"),
    ("SalesReturn", "SalesOrderID", "SalesOrder", "SalesOrderID"),

    ("SalesReturnLine", "SalesReturnID", "SalesReturn", "SalesReturnID"),
    ("SalesReturnLine", "ItemID", "Item", "ItemID"),
    ("SalesReturnLine", "ShipmentLineID", "ShipmentLine", "ShipmentLineID"),

    ("PurchaseOrderLine", "ItemID", "Item", "ItemID"),

    (
        "PurchaseOrderLine",
        "PurchaseOrderID",
        "PurchaseOrder",
        "PurchaseOrderID",
    ),

    (
        "PurchaseOrderLine",
        "RequisitionID",
        "PurchaseRequisition",
        "RequisitionID",
    ),

    (
        "PurchaseRequisition",
        "SupplyPlanRecommendationID",
        "SupplyPlanRecommendation",
        "SupplyPlanRecommendationID",
    ),

    (
        "WorkOrder",
        "SupplyPlanRecommendationID",
        "SupplyPlanRecommendation",
        "SupplyPlanRecommendationID",
    ),

    ("WorkOrder", "ItemID", "Item", "ItemID"),
    ("WorkOrder", "WarehouseID", "Warehouse", "WarehouseID"),
    ("SalesOrderLine", "ItemID", "Item", "ItemID"),
    ("SalesOrderLine", "SalesOrderID", "SalesOrder", "SalesOrderID"),
]

# ============================================================
# 5. DATE AND MOVEMENT REGISTRIES
# ============================================================

DATE_FIELDS = {
    "InventoryPolicy": [
        "EffectiveStartDate",
        "EffectiveEndDate",
    ],

    "DemandForecast": [
        "ForecastWeekStartDate",
        "ForecastWeekEndDate",
        "ApprovedDate",
    ],

    "MaterialRequirementPlan": [
        "BucketWeekStartDate",
        "BucketWeekEndDate",
    ],

    "SupplyPlanRecommendation": [
        "RecommendationDate",
        "BucketWeekStartDate",
        "BucketWeekEndDate",
        "NeedByDate",
        "ReleaseByDate",
    ],

    "GoodsReceipt": ["ReceiptDate"],
    "MaterialIssue": ["IssueDate"],
    "ProductionCompletion": ["CompletionDate"],
    "Shipment": ["ShipmentDate", "DeliveryDate"],
    "SalesReturn": ["ReturnDate"],
    "PurchaseOrder": ["OrderDate", "ExpectedDeliveryDate"],
    "SalesOrder": ["OrderDate", "RequestedDeliveryDate"],
    "PurchaseRequisition": ["RequestDate", "ApprovedDate"],
    "WorkOrder": ["ReleasedDate", "DueDate", "CompletedDate"],
}

MOVEMENT_REGISTRY = [
    {
        "Type": "PURCHASE_RECEIPT",
        "Header": "GoodsReceipt",
        "Line": "GoodsReceiptLine",
        "Key": "GoodsReceiptID",
        "Date": "ReceiptDate",
        "Quantity": "QuantityReceived",
        "Cost": "ExtendedStandardCost",
        "Direction": "INBOUND",
    },
    {
        "Type": "PRODUCTION_RECEIPT",
        "Header": "ProductionCompletion",
        "Line": "ProductionCompletionLine",
        "Key": "ProductionCompletionID",
        "Date": "CompletionDate",
        "Quantity": "QuantityCompleted",
        "Cost": "ExtendedStandardTotalCost",
        "Direction": "INBOUND",
    },
    {
        "Type": "MATERIAL_ISSUE",
        "Header": "MaterialIssue",
        "Line": "MaterialIssueLine",
        "Key": "MaterialIssueID",
        "Date": "IssueDate",
        "Quantity": "QuantityIssued",
        "Cost": "ExtendedStandardCost",
        "Direction": "OUTBOUND",
    },
    {
        "Type": "CUSTOMER_SHIPMENT",
        "Header": "Shipment",
        "Line": "ShipmentLine",
        "Key": "ShipmentID",
        "Date": "ShipmentDate",
        "Quantity": "QuantityShipped",
        "Cost": "ExtendedStandardCost",
        "Direction": "OUTBOUND",
    },
    {
        "Type": "CUSTOMER_RETURN",
        "Header": "SalesReturn",
        "Line": "SalesReturnLine",
        "Key": "SalesReturnID",
        "Date": "ReturnDate",
        "Quantity": "QuantityReturned",
        "Cost": "ExtendedStandardCost",
        "Direction": "RETURN_REQUIRES_DISPOSITION",
    },
]

# ============================================================
# 6. UTILITY FUNCTIONS
# ============================================================

def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'

def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest().upper()

def write_json(path, data):
    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

def write_csv(path, records, empty_fields=None):
    fields = list(
        dict.fromkeys(
            key
            for record in records
            for key in record
        )
    )

    if not fields:
        fields = empty_fields or ["Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(records)

def control(name, expected, actual, fatal=False):
    passed = expected == actual

    CONTROLS.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed and fatal:
        raise RuntimeError(
            f"{name}: expected {expected}; actual {actual}"
        )

    return passed

def database_hashes():
    result = {}

    for name, path in DATABASES.items():

        if not path.is_file():
            raise FileNotFoundError(path)

        result[name] = sha256_file(path)

    return result

def verify_sidecars():
    for name, path in DATABASES.items():

        for suffix in ("-wal", "-journal", "-shm"):

            sidecar = Path(str(path) + suffix)

            control(
                f"{name}: no {suffix} sidecar",
                False,
                sidecar.exists(),
                fatal=True,
            )

def connect_read_only():
    connection = sqlite3.connect(
        DATABASES["Production"].resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.execute("PRAGMA query_only = ON")

    return connection

def scalar(connection, sql, parameters=()):
    return connection.execute(
        sql,
        parameters,
    ).fetchone()[0]

def table_columns(connection, table):
    return {
        row[1]: row[2]
        for row in connection.execute(
            f"PRAGMA table_info({quote(table)})"
        )
    }

def parse_decimal(value):
    if value is None:
        return None, "NULL"

    text = str(value).strip()

    if not text:
        return None, "BLANK"

    if not NUMERIC_PATTERN.fullmatch(text):
        return None, "INVALID_FORMAT"

    try:
        number = Decimal(text)

        if not number.is_finite():
            return None, "NON_FINITE"

        return number, "VALID"

    except InvalidOperation:
        return None, "INVALID_DECIMAL"

def parse_date(value):
    if value is None:
        return None, "NULL"

    text = str(value).strip()

    if not text:
        return None, "BLANK"

    try:
        return date.fromisoformat(text), "VALID"

    except ValueError:
        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00")
            )
            return parsed.date(), "VALID_TIMESTAMP"

        except ValueError:
            return None, "INVALID"

# ============================================================
# 7. HISTORICAL EVIDENCE VERIFICATION
# ============================================================

def verify_historical_evidence():

    summary_path = VALIDATION_ROOT / (
        PREVIOUS_RUN
        + "_679_inventory_source_assessment_summary.json"
    )

    with summary_path.open(encoding="utf-8-sig") as file:
        previous = json.load(file)

    expected = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "37A",
        "Source_Assessment_Passed": True,
        "Controls_Assessed": 961,
        "Controls_Passed": 961,
        "Controls_Failed": 0,
        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "Ready_For_Script_37B_Design_Review": True,
        "Manufacturing_Certification_Continuity_Verified": True,
        "Database_SHA256_After": EXPECTED_HASHES,
    }

    for key, value in expected.items():
        control(
            f"Historical summary: {key}",
            value,
            previous.get(key),
            fatal=True,
        )

    hashes = previous["Report_SHA256"]

    control(
        "Historical supporting report count",
        13,
        len(hashes),
        fatal=True,
    )

    for filename, expected_hash in hashes.items():

        path = VALIDATION_ROOT / (
            PREVIOUS_RUN + "_" + filename
        )

        actual_hash = sha256_file(path)

        passed = control(
            f"Historical report hash: {filename}",
            expected_hash,
            actual_hash,
            fatal=True,
        )

        EVIDENCE.append({
            "Filename": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS" if passed else "FAIL",
        })

    return sha256_file(summary_path)

# ============================================================
# 8. DATABASE STRUCTURE VALIDATION
# ============================================================

def validate_database_structure(connection):

    control(
        "Production database integrity",
        "ok",
        scalar(connection, "PRAGMA integrity_check"),
        fatal=True,
    )

    control(
        "Read-only query protection",
        1,
        scalar(connection, "PRAGMA query_only"),
        fatal=True,
    )

    tables = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """,
    )

    views = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """,
    )

    control(
        "Production source and audit tables",
        EXPECTED_TABLES,
        tables,
        fatal=True,
    )

    control(
        "Existing enterprise views",
        EXPECTED_VIEWS,
        views,
        fatal=True,
    )

    for table, key in PRIMARY_KEYS.items():

        columns = table_columns(connection, table)

        control(
            f"{table}: primary key column exists",
            True,
            key in columns,
            fatal=True,
        )

    for table, fields in NUMERIC_FIELDS.items():

        columns = table_columns(connection, table)

        for column in fields:

            control(
                f"{table}.{column}: source column exists",
                True,
                column in columns,
                fatal=True,
            )

# ============================================================
# 9. NUMERICAL TEXT VALIDATION
# ============================================================

def validate_numeric_fields(connection):

    for table, fields in NUMERIC_FIELDS.items():

        print(f"  Validating numerical fields: {table}")

        key = PRIMARY_KEYS[table]

        selected = [key] + list(fields)

        sql = (
            "SELECT "
            + ", ".join(quote(c) for c in selected)
            + f" FROM {quote(table)}"
        )

        profiles = {}

        for column, role in fields.items():

            profiles[column] = {
                "Table": table,
                "Column": column,
                "Semantic_Role": role,
                "Rows": 0,
                "Valid_Numeric": 0,
                "Nulls": 0,
                "Blanks": 0,
                "Invalid_Numeric": 0,
                "Negative_Values": 0,
                "Zero_Values": 0,
                "Positive_Values": 0,
                "Fractional_Values": 0,
                "More_Than_Two_Decimal_Places": 0,
                "Maximum_Decimal_Places": 0,
                "Minimum": None,
                "Maximum": None,
            }

        for row in connection.execute(sql):

            source_key = row[0]

            for index, column in enumerate(fields, start=1):

                profile = profiles[column]

                profile["Rows"] += 1

                raw_value = row[index]

                number, status = parse_decimal(raw_value)

                if status == "NULL":
                    profile["Nulls"] += 1
                    continue

                if status == "BLANK":
                    profile["Blanks"] += 1

                elif status != "VALID":
                    profile["Invalid_Numeric"] += 1

                else:
                    profile["Valid_Numeric"] += 1

                    if number < 0:
                        profile["Negative_Values"] += 1
                    elif number == 0:
                        profile["Zero_Values"] += 1
                    else:
                        profile["Positive_Values"] += 1

                    if number != number.to_integral_value():
                        profile["Fractional_Values"] += 1

                    decimal_places = max(
                        0,
                        -number.as_tuple().exponent,
                    )

                    profile["Maximum_Decimal_Places"] = max(
                        profile["Maximum_Decimal_Places"],
                        decimal_places,
                    )

                    if decimal_places > 2:
                        profile[
                            "More_Than_Two_Decimal_Places"
                        ] += 1

                    if (
                        profile["Minimum"] is None
                        or number < profile["Minimum"]
                    ):
                        profile["Minimum"] = number

                    if (
                        profile["Maximum"] is None
                        or number > profile["Maximum"]
                    ):
                        profile["Maximum"] = number

                    continue

                if len(NUMERIC_EXCEPTIONS) < MAX_EXCEPTION_DETAILS:

                    NUMERIC_EXCEPTIONS.append({
                        "Table": table,
                        "Column": column,
                        "Source_Key": source_key,
                        "Raw_Value": raw_value,
                        "Exception": status,
                    })

        for column, profile in profiles.items():

            accounted = (
                profile["Valid_Numeric"]
                + profile["Nulls"]
                + profile["Blanks"]
                + profile["Invalid_Numeric"]
            )

            control(
                f"{table}.{column}: numerical classification coverage",
                profile["Rows"],
                accounted,
            )

            control(
                f"{table}.{column}: sign classification",
                profile["Valid_Numeric"],
                (
                    profile["Negative_Values"]
                    + profile["Zero_Values"]
                    + profile["Positive_Values"]
                ),
            )

            profile["Numeric_Conversion_Ready"] = (
                profile["Invalid_Numeric"] == 0
                and profile["Blanks"] == 0
            )

            profile["Business_Meaning_Confirmed"] = False
            profile["Currency_Confirmed"] = False

            NUMERIC_PROFILES.append(profile)

# ============================================================
# 10. ANALYTICAL GRAIN VALIDATION
# ============================================================

def assess_grain(
    connection,
    table,
    columns,
    label,
    where="1=1",
    required=False,
):

    column_sql = ", ".join(
        quote(column) for column in columns
    )

    null_condition = " OR ".join(
        f"{quote(column)} IS NULL"
        f" OR TRIM(CAST({quote(column)} AS TEXT)) = ''"
        for column in columns
    )

    rows = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {quote(table)}
        WHERE {where}
        """,
    )

    null_rows = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {quote(table)}
        WHERE ({where})
          AND ({null_condition})
        """,
    )

    distinct_keys = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {column_sql}
            FROM {quote(table)}
            WHERE ({where})
              AND NOT ({null_condition})
            GROUP BY {column_sql}
        )
        """,
    )

    duplicate_excess = (
        rows - null_rows - distinct_keys
    )

    unique = (
        null_rows == 0
        and duplicate_excess == 0
    )

    GRAINS.append({
        "Table": table,
        "Grain_Label": label,
        "Candidate_Key": "|".join(columns),
        "Filter": where,
        "Rows": rows,
        "Null_Key_Rows": null_rows,
        "Distinct_Non_Null_Keys": distinct_keys,
        "Duplicate_Excess_Rows": duplicate_excess,
        "Technical_Uniqueness": unique,
        "Business_Grain_Approved": False,
    })

    control(
        f"{table}: {label}: grain accounting",
        rows,
        null_rows + distinct_keys + duplicate_excess,
    )

    if required:

        control(
            f"{table}: {label}: required uniqueness",
            True,
            unique,
        )

def validate_grains(connection):

    for table, key in PRIMARY_KEYS.items():

        assess_grain(
            connection,
            table,
            [key],
            "SOURCE_PRIMARY_KEY",
            required=True,
        )

    candidates = [
        (
            "InventoryPolicy",
            ["ItemID", "WarehouseID"],
            "ACTIVE_ITEM_WAREHOUSE_POLICY",
            "IsActive = 1",
        ),
        (
            "InventoryPolicy",
            [
                "ItemID",
                "WarehouseID",
                "EffectiveStartDate",
            ],
            "POLICY_EFFECTIVE_DATE_GRAIN",
            "1=1",
        ),
        (
            "DemandForecast",
            [
                "ItemID",
                "WarehouseID",
                "ForecastWeekStartDate",
                "ForecastVersion",
            ],
            "FORECAST_VERSION_GRAIN",
            "1=1",
        ),
        (
            "DemandForecast",
            [
                "ItemID",
                "WarehouseID",
                "ForecastWeekStartDate",
            ],
            "CURRENT_FORECAST_GRAIN",
            "IsCurrent = 1",
        ),
        (
            "MaterialRequirementPlan",
            [
                "ParentItemID",
                "ComponentItemID",
                "WarehouseID",
                "BucketWeekStartDate",
            ],
            "MATERIAL_REQUIREMENT_GRAIN",
            "1=1",
        ),
        (
            "SupplyPlanRecommendation",
            [
                "ItemID",
                "WarehouseID",
                "BucketWeekStartDate",
                "RecommendationType",
            ],
            "RECOMMENDATION_BUCKET_GRAIN",
            "1=1",
        ),
    ]

    for table, columns, label, where in candidates:

        assess_grain(
            connection,
            table,
            columns,
            label,
            where,
        )

# ============================================================
# 11. RELATIONSHIP VALIDATION
# ============================================================

def validate_relationships(connection):

    for child, child_key, parent, parent_key in (
        RELATIONSHIP_REGISTRY
    ):

        parent_counts = Counter(
            row[0]
            for row in connection.execute(
                f"""
                SELECT {quote(parent_key)}
                FROM {quote(parent)}
                """
            )
            if row[0] is not None
        )

        parent_duplicates = sum(
            count - 1
            for count in parent_counts.values()
            if count > 1
        )

        rows = 0
        nulls = 0
        matched = 0
        unmatched = 0
        ambiguous = 0
        distinct_child_keys = set()

        for (value,) in connection.execute(
            f"""
            SELECT {quote(child_key)}
            FROM {quote(child)}
            """
        ):

            rows += 1

            if value is None or str(value).strip() == "":
                nulls += 1
                continue

            distinct_child_keys.add(value)

            count = parent_counts.get(value, 0)

            if count == 1:
                matched += 1
            elif count == 0:
                unmatched += 1
            else:
                ambiguous += 1

        eligible = rows - nulls

        coverage = (
            round(matched / eligible * 100, 8)
            if eligible
            else None
        )

        control(
            f"{child}.{child_key} -> {parent}: relationship accounting",
            rows,
            nulls + matched + unmatched + ambiguous,
        )

        RELATIONSHIPS.append({
            "Child_Table": child,
            "Child_Key": child_key,
            "Parent_Table": parent,
            "Parent_Key": parent_key,
            "Child_Rows": rows,
            "Null_Child_Keys": nulls,
            "Matched_Child_Keys": matched,
            "Unmatched_Child_Keys": unmatched,
            "Ambiguous_Child_Keys": ambiguous,
            "Parent_Duplicate_Excess": parent_duplicates,
            "Distinct_Child_Keys": len(distinct_child_keys),
            "Eligible_Key_Coverage_Percentage": coverage,
            "Technical_Key_Coverage": (
                unmatched == 0
                and ambiguous == 0
                and parent_duplicates == 0
            ),
            "Business_Relationship_Approved": False,
        })

# ============================================================
# 12. DATE VALIDATION
# ============================================================

def validate_dates(connection):

    for table, columns in DATE_FIELDS.items():

        for column in columns:

            counts = Counter()
            earliest = None
            latest = None

            for (value,) in connection.execute(
                f"""
                SELECT {quote(column)}
                FROM {quote(table)}
                """
            ):

                parsed, status = parse_date(value)

                counts[status] += 1

                if parsed is not None:

                    if earliest is None or parsed < earliest:
                        earliest = parsed

                    if latest is None or parsed > latest:
                        latest = parsed

            rows = sum(counts.values())

            control(
                f"{table}.{column}: date classification coverage",
                scalar(
                    connection,
                    f"SELECT COUNT(*) FROM {quote(table)}",
                ),
                rows,
            )

            DATE_PROFILES.append({
                "Table": table,
                "Column": column,
                "Rows": rows,
                "Valid_Dates": counts["VALID"],
                "Valid_Timestamps": counts["VALID_TIMESTAMP"],
                "Nulls": counts["NULL"],
                "Blanks": counts["BLANK"],
                "Invalid_Dates": counts["INVALID"],
                "Earliest_Date": earliest,
                "Latest_Date": latest,
                "Business_Date_Semantics_Approved": False,
            })

# ============================================================
# 13. STATUS AND CATEGORY PROFILING
# ============================================================

def profile_statuses(connection):

    status_columns = {
        "Item": [
            "ItemType",
            "ItemGroup",
            "UnitOfMeasure",
            "SupplyMode",
            "LifecycleStatus",
            "IsActive",
        ],
        "InventoryPolicy": [
            "PolicyType",
            "PlanningGroup",
            "IsActive",
        ],
        "DemandForecast": [
            "ForecastMethod",
            "ForecastVersion",
            "IsCurrent",
        ],
        "SupplyPlanRecommendation": [
            "RecommendationType",
            "PriorityCode",
            "SupplyMode",
            "RecommendationStatus",
            "ConvertedDocumentType",
        ],
        "GoodsReceipt": ["Status"],
        "MaterialIssue": ["Status"],
        "ProductionCompletion": ["Status"],
        "Shipment": ["Status"],
        "SalesReturn": ["Status", "ReasonCode"],
        "PurchaseOrder": ["Status"],
        "SalesOrder": ["Status"],
        "PurchaseRequisition": ["Status"],
        "WorkOrder": ["Status"],
    }

    for table, columns in status_columns.items():

        for column in columns:

            sql = f"""
                SELECT {quote(column)}, COUNT(*)
                FROM {quote(table)}
                GROUP BY {quote(column)}
                ORDER BY COUNT(*) DESC
            """

            total = 0

            for value, count in connection.execute(sql):

                total += count

                STATUS_PROFILES.append({
                    "Table": table,
                    "Column": column,
                    "Value": value,
                    "Is_Null": value is None,
                    "Records": count,
                    "Business_Eligibility_Approved": False,
                })

            control(
                f"{table}.{column}: category coverage",
                scalar(
                    connection,
                    f"SELECT COUNT(*) FROM {quote(table)}",
                ),
                total,
            )

# ============================================================
# 14. INVENTORY POLICY VALIDATION
# ============================================================

def validate_inventory_policies(connection):

    sql = """
        SELECT
            InventoryPolicyID,
            ItemID,
            WarehouseID,
            SafetyStockQuantity,
            ReorderPointQuantity,
            ReorderQuantity,
            EffectiveStartDate,
            EffectiveEndDate,
            IsActive
        FROM InventoryPolicy
    """

    active_groups = Counter()
    intervals = {}

    for row in connection.execute(sql):

        (
            policy_id,
            item_id,
            warehouse_id,
            safety_raw,
            reorder_raw,
            order_raw,
            start_raw,
            end_raw,
            active,
        ) = row

        safety, _ = parse_decimal(safety_raw)
        reorder, _ = parse_decimal(reorder_raw)
        order_qty, _ = parse_decimal(order_raw)

        start_date, start_status = parse_date(start_raw)
        end_date, end_status = parse_date(end_raw)

        group = (item_id, warehouse_id)

        if active == 1:
            active_groups[group] += 1

        reversed_dates = (
            start_date is not None
            and end_date is not None
            and end_date < start_date
        )

        reorder_below_safety = (
            safety is not None
            and reorder is not None
            and reorder < safety
        )

        negative_threshold = any(
            value is not None and value < 0
            for value in (safety, reorder, order_qty)
        )

        if (
            start_date is not None
            and end_status in (
                "VALID",
                "VALID_TIMESTAMP",
                "NULL",
                "BLANK",
            )
            and not reversed_dates
        ):

            intervals.setdefault(group, []).append(
                (
                    start_date,
                    end_date or date.max,
                    policy_id,
                )
            )

        POLICY_PROFILES.append({
            "InventoryPolicyID": policy_id,
            "ItemID": item_id,
            "WarehouseID": warehouse_id,
            "IsActive": active,
            "Start_Date_Status": start_status,
            "End_Date_Status": end_status,
            "Reversed_Effective_Dates": reversed_dates,
            "Reorder_Point_Below_Safety_Stock": reorder_below_safety,
            "Negative_Threshold": negative_threshold,
            "Active_Policy_Count": 0,
            "Overlapping_Effective_Period": False,
            "Policy_Business_Approved": False,
        })

    overlapping_ids = set()

    for group, records in intervals.items():

        records.sort()

        for i, first in enumerate(records):

            for second in records[i + 1:]:

                if second[0] > first[1]:
                    break

                overlapping_ids.add(first[2])
                overlapping_ids.add(second[2])

    for record in POLICY_PROFILES:

        group = (
            record["ItemID"],
            record["WarehouseID"],
        )

        record["Active_Policy_Count"] = (
            active_groups.get(group, 0)
        )

        record["Overlapping_Effective_Period"] = (
            record["InventoryPolicyID"]
            in overlapping_ids
        )

    control(
        "Inventory policy record coverage",
        scalar(
            connection,
            "SELECT COUNT(*) FROM InventoryPolicy",
        ),
        len(POLICY_PROFILES),
    )

# ============================================================
# 15. FORECAST VERSION VALIDATION
# ============================================================

def validate_forecasts(connection):

    sql = """
        SELECT
            ItemID,
            WarehouseID,
            ForecastWeekStartDate,
            COUNT(*) AS Records,
            COUNT(DISTINCT ForecastVersion) AS Versions,
            SUM(
                CASE WHEN IsCurrent = 1
                     THEN 1 ELSE 0 END
            ) AS CurrentRecords,
            SUM(
                CASE WHEN IsCurrent = 1
                       AND ApprovedDate IS NOT NULL
                       AND TRIM(ApprovedDate) <> ''
                     THEN 1 ELSE 0 END
            ) AS CurrentWithApprovalDate
        FROM DemandForecast
        GROUP BY
            ItemID,
            WarehouseID,
            ForecastWeekStartDate
    """

    total = 0

    for row in connection.execute(sql):

        (
            item_id,
            warehouse_id,
            week,
            records,
            versions,
            current,
            current_with_approval,
        ) = row

        total += records

        FORECAST_PROFILES.append({
            "ItemID": item_id,
            "WarehouseID": warehouse_id,
            "ForecastWeekStartDate": week,
            "Forecast_Records": records,
            "Distinct_Versions": versions,
            "Current_Records": current,
            "Current_With_Approval_Date": current_with_approval,
            "No_Current_Record": current == 0,
            "Multiple_Current_Records": current > 1,
            "Unique_Current_Record": current == 1,
            "Forecast_Selection_Approved": False,
        })

    control(
        "Forecast group record coverage",
        scalar(
            connection,
            "SELECT COUNT(*) FROM DemandForecast",
        ),
        total,
    )

# ============================================================
# 16. SUPPLY RECOMMENDATION LINKAGE
# ============================================================

def validate_recommendation_conversion(connection):

    requisitions = {}
    work_orders = {}
    material_plans = {}

    for recommendation, document in connection.execute(
        """
        SELECT
            SupplyPlanRecommendationID,
            RequisitionID
        FROM PurchaseRequisition
        WHERE SupplyPlanRecommendationID IS NOT NULL
        """
    ):

        requisitions.setdefault(
            recommendation, set()
        ).add(document)

    for recommendation, document in connection.execute(
        """
        SELECT
            SupplyPlanRecommendationID,
            WorkOrderID
        FROM WorkOrder
        WHERE SupplyPlanRecommendationID IS NOT NULL
        """
    ):

        work_orders.setdefault(
            recommendation, set()
        ).add(document)

    for recommendation, count in connection.execute(
        """
        SELECT
            SupplyPlanRecommendationID,
            COUNT(*)
        FROM MaterialRequirementPlan
        WHERE SupplyPlanRecommendationID IS NOT NULL
        GROUP BY SupplyPlanRecommendationID
        """
    ):

        material_plans[recommendation] = count

    document_sets = {}

    for table, key in [
        ("PurchaseRequisition", "RequisitionID"),
        ("PurchaseOrder", "PurchaseOrderID"),
        ("WorkOrder", "WorkOrderID"),
    ]:

        document_sets[table] = {
            row[0]
            for row in connection.execute(
                f"""
                SELECT {quote(key)}
                FROM {quote(table)}
                """
            )
        }

    sql = """
        SELECT
            SupplyPlanRecommendationID,
            ItemID,
            WarehouseID,
            RecommendationType,
            RecommendationStatus,
            ConvertedDocumentType,
            ConvertedDocumentID
        FROM SupplyPlanRecommendation
    """

    for row in connection.execute(sql):

        (
            recommendation_id,
            item_id,
            warehouse_id,
            recommendation_type,
            recommendation_status,
            document_type,
            document_id,
        ) = row

        requisition_ids = requisitions.get(
            recommendation_id, set()
        )

        work_order_ids = work_orders.get(
            recommendation_id, set()
        )

        matches = [
            table
            for table, identifiers in document_sets.items()
            if document_id is not None
            and document_id in identifiers
        ]

        CONVERSION_PROFILES.append({
            "SupplyPlanRecommendationID": recommendation_id,
            "ItemID": item_id,
            "WarehouseID": warehouse_id,
            "RecommendationType": recommendation_type,
            "RecommendationStatus": recommendation_status,
            "ConvertedDocumentType": document_type,
            "ConvertedDocumentID": document_id,
            "Matching_Document_Tables": "|".join(matches),
            "Matching_Document_Table_Count": len(matches),
            "Linked_Purchase_Requisitions": len(requisition_ids),
            "Linked_Work_Orders": len(work_order_ids),
            "Linked_Material_Requirement_Rows": (
                material_plans.get(recommendation_id, 0)
            ),
            "Direct_Requisition_Link_Matches": (
                document_id in requisition_ids
            ),
            "Direct_Work_Order_Link_Matches": (
                document_id in work_order_ids
            ),
            "Conversion_Business_Approved": False,
        })

    control(
        "Supply recommendation conversion coverage",
        scalar(
            connection,
            "SELECT COUNT(*) FROM SupplyPlanRecommendation",
        ),
        len(CONVERSION_PROFILES),
    )

# ============================================================
# 17. RECORDED MOVEMENT FEASIBILITY
# ============================================================

def validate_movements(connection):

    for definition in MOVEMENT_REGISTRY:

        header = definition["Header"]
        line = definition["Line"]
        key = definition["Key"]
        quantity = definition["Quantity"]
        cost = definition["Cost"]
        movement_date = definition["Date"]

        sql = f"""
            SELECT
                h.Status,
                h.WarehouseID,
                h.{quote(movement_date)},
                l.ItemID,
                i.UnitOfMeasure,
                l.{quote(quantity)},
                l.{quote(cost)},
                h.{quote(key)},
                w.WarehouseID,
                i.ItemID
            FROM {quote(line)} AS l
            LEFT JOIN {quote(header)} AS h
                ON l.{quote(key)} = h.{quote(key)}
            LEFT JOIN Warehouse AS w
                ON h.WarehouseID = w.WarehouseID
            LEFT JOIN Item AS i
                ON l.ItemID = i.ItemID
        """

        groups = {}

        for row in connection.execute(sql):

            (
                status,
                warehouse_id,
                date_value,
                item_id,
                unit,
                quantity_value,
                cost_value,
                matched_header,
                matched_warehouse,
                matched_item,
            ) = row

            group_key = (
                status,
                warehouse_id,
                item_id,
                unit,
            )

            if group_key not in groups:

                groups[group_key] = {
                    "Movement_Type": definition["Type"],
                    "Proposed_Direction": definition["Direction"],
                    "Source_Header": header,
                    "Source_Line": line,
                    "Source_Status": status,
                    "WarehouseID": warehouse_id,
                    "ItemID": item_id,
                    "UnitOfMeasure": unit,
                    "Line_Records": 0,
                    "Valid_Quantity_Records": 0,
                    "Invalid_Or_Missing_Quantity": 0,
                    "Negative_Quantity_Records": 0,
                    "Recorded_Quantity_Total": Decimal("0"),
                    "Valid_Cost_Records": 0,
                    "Invalid_Or_Missing_Cost": 0,
                    "Recorded_Standard_Cost_Total": Decimal("0"),
                    "Missing_Header": 0,
                    "Missing_Warehouse": 0,
                    "Missing_Item": 0,
                    "Missing_Unit_Of_Measure": 0,
                    "Invalid_Or_Missing_Date": 0,
                    "Movement_Eligibility_Approved": False,
                    "Actual_Stock_Balance_Confirmed": False,
                    "Currency_Confirmed": False,
                }

            record = groups[group_key]

            record["Line_Records"] += 1

            qty, qty_status = parse_decimal(quantity_value)
            amount, amount_status = parse_decimal(cost_value)

            parsed_date, _ = parse_date(date_value)

            if qty_status == "VALID":

                record["Valid_Quantity_Records"] += 1
                record["Recorded_Quantity_Total"] += qty

                if qty < 0:
                    record["Negative_Quantity_Records"] += 1

            else:
                record["Invalid_Or_Missing_Quantity"] += 1

            if amount_status == "VALID":

                record["Valid_Cost_Records"] += 1
                record["Recorded_Standard_Cost_Total"] += amount

            else:
                record["Invalid_Or_Missing_Cost"] += 1

            if matched_header is None:
                record["Missing_Header"] += 1

            if matched_warehouse is None:
                record["Missing_Warehouse"] += 1

            if matched_item is None:
                record["Missing_Item"] += 1

            if unit is None or str(unit).strip() == "":
                record["Missing_Unit_Of_Measure"] += 1

            if parsed_date is None:
                record["Invalid_Or_Missing_Date"] += 1

        records = list(groups.values())

        MOVEMENT_PROFILES.extend(records)

        source_rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(line)}",
        )

        grouped_rows = sum(
            record["Line_Records"]
            for record in records
        )

        control(
            f"{definition['Type']}: movement line preservation",
            source_rows,
            grouped_rows,
        )

        control(
            f"{definition['Type']}: quantity classification",
            grouped_rows,
            sum(
                record["Valid_Quantity_Records"]
                + record["Invalid_Or_Missing_Quantity"]
                for record in records
            ),
        )

        control(
            f"{definition['Type']}: cost classification",
            grouped_rows,
            sum(
                record["Valid_Cost_Records"]
                + record["Invalid_Or_Missing_Cost"]
                for record in records
            ),
        )

        print(
            f"  {definition['Type']}: "
            f"{source_rows:,} source lines; "
            f"{len(records):,} groups"
        )

# ============================================================
# 18. PROPOSED VIEW FEASIBILITY
# ============================================================

def assess_view_feasibility(connection):

    registry = [
        (
            "vw_inv_item",
            ["Item"],
            "Item master",
            "SOURCE_STRUCTURE_AVAILABLE",
        ),
        (
            "vw_inv_warehouse",
            ["Warehouse"],
            "Warehouse master",
            "SOURCE_STRUCTURE_AVAILABLE",
        ),
        (
            "vw_inv_policy",
            ["InventoryPolicy", "Item", "Warehouse"],
            "Inventory policy records",
            "NUMERIC_AND_RELATIONSHIP_REVIEW",
        ),
        (
            "vw_inv_policy_coverage",
            ["InventoryPolicy", "Item", "Warehouse"],
            "Policy coverage",
            "ELIGIBLE_ITEM_WAREHOUSE_SCOPE_REQUIRED",
        ),
        (
            "vw_inv_demand_forecast",
            ["DemandForecast"],
            "Forecast detail",
            "NUMERIC_AND_VERSION_REVIEW",
        ),
        (
            "vw_inv_forecast_weekly",
            ["DemandForecast"],
            "Weekly forecast",
            "CURRENT_FORECAST_GRAIN_REVIEW",
        ),
        (
            "vw_inv_material_requirement",
            ["MaterialRequirementPlan"],
            "Material planning",
            "NON_ADDITIVE_BALANCE_REVIEW",
        ),
        (
            "vw_inv_supply_recommendation",
            ["SupplyPlanRecommendation"],
            "Supply recommendations",
            "NUMERIC_AND_STATUS_REVIEW",
        ),
        (
            "vw_inv_projected_shortage",
            ["SupplyPlanRecommendation"],
            "Projected shortage indicators",
            "PLANNING_SHORTAGE_NOT_ACTUAL_STOCKOUT",
        ),
        (
            "vw_inv_replenishment_priority",
            ["SupplyPlanRecommendation"],
            "Recommendation priority",
            "PRIORITY_CODE_REVIEW",
        ),
        (
            "vw_inv_recommendation_conversion",
            [
                "SupplyPlanRecommendation",
                "PurchaseRequisition",
                "PurchaseOrder",
                "WorkOrder",
            ],
            "Recommendation conversion",
            "DOCUMENT_LINKAGE_REVIEW",
        ),
        (
            "vw_inv_goods_receipt",
            ["GoodsReceipt"],
            "Receipt headers",
            "TRANSACTION_STATUS_REVIEW",
        ),
        (
            "vw_inv_goods_receipt_line",
            ["GoodsReceipt", "GoodsReceiptLine"],
            "Receipt lines",
            "NUMERIC_AND_RELATIONSHIP_REVIEW",
        ),
        (
            "vw_inv_production_receipt",
            ["ProductionCompletion", "ProductionCompletionLine"],
            "Production receipts",
            "TRANSACTION_STATUS_REVIEW",
        ),
        (
            "vw_inv_material_issue",
            ["MaterialIssue", "MaterialIssueLine"],
            "Material issues",
            "TRANSACTION_STATUS_REVIEW",
        ),
        (
            "vw_inv_shipment",
            ["Shipment", "ShipmentLine"],
            "Customer shipments",
            "TRANSACTION_STATUS_REVIEW",
        ),
        (
            "vw_inv_sales_return",
            ["SalesReturn", "SalesReturnLine"],
            "Customer returns",
            "RETURN_DISPOSITION_UNCONFIRMED",
        ),
        (
            "vw_inv_recorded_movement",
            [
                "GoodsReceiptLine",
                "ProductionCompletionLine",
                "MaterialIssueLine",
                "ShipmentLine",
                "SalesReturnLine",
            ],
            "Recorded movement events",
            "NOT_A_COMPLETE_INVENTORY_LEDGER",
        ),
        (
            "vw_inv_monthly_movement",
            ["Item", "Warehouse"],
            "Monthly recorded movements",
            "MOVEMENT_GRAIN_AND_UNIT_REVIEW",
        ),
        (
            "vw_inv_item_warehouse_movement",
            ["Item", "Warehouse"],
            "Item and warehouse movements",
            "MOVEMENT_GRAIN_AND_UNIT_REVIEW",
        ),
        (
            "vw_inv_policy_risk",
            ["InventoryPolicy", "SupplyPlanRecommendation"],
            "Projected policy exposure",
            "EFFECTIVE_DATE_AND_PLANNING_GRAIN_REVIEW",
        ),
        (
            "vw_inv_planning_performance",
            ["DemandForecast", "SupplyPlanRecommendation"],
            "Planning performance",
            "VERSION_AND_DENOMINATOR_REVIEW",
        ),
        (
            "vw_inv_warehouse_performance",
            ["Warehouse"],
            "Warehouse operational activity",
            "MOVEMENT_ELIGIBILITY_REVIEW",
        ),
        (
            "vw_inv_item_performance",
            ["Item"],
            "Item-level planning and movements",
            "CROSS_SOURCE_GRAIN_REVIEW",
        ),
        (
            "vw_inv_monthly_performance",
            ["DemandForecast", "SupplyPlanRecommendation"],
            "Monthly planning and operational activity",
            "PERIOD_AND_AGGREGATION_REVIEW",
        ),
    ]

    for view, tables, purpose, requirement in registry:

        available = all(
            bool(table_columns(connection, table))
            for table in tables
        )

        FEASIBILITY.append({
            "Proposed_View": view,
            "Source_Tables": "|".join(tables),
            "Analytical_Purpose": purpose,
            "Listed_Source_Tables_Available": available,
            "Remaining_Design_Requirement": requirement,
            "Final_SQL_Design_Approved": False,
            "Business_KPI_Approved": False,
        })

        control(
            f"{view}: listed source tables available",
            True,
            available,
        )

# ============================================================
# 19. REPORT GENERATION
# ============================================================

def generate_reports():

    reports = {
        "680_inventory_supplementary_evidence.csv":
            EVIDENCE,

        "681_inventory_numeric_text_validation.csv":
            NUMERIC_PROFILES,

        "682_inventory_numeric_exceptions.csv":
            NUMERIC_EXCEPTIONS,

        "683_inventory_source_relationship_validation.csv":
            RELATIONSHIPS,

        "684_inventory_analytical_grain_validation.csv":
            GRAINS,

        "685_inventory_date_validation.csv":
            DATE_PROFILES,

        "686_inventory_status_eligibility_profiles.csv":
            STATUS_PROFILES,

        "687_inventory_policy_validation.csv":
            POLICY_PROFILES,

        "688_inventory_forecast_version_validation.csv":
            FORECAST_PROFILES,

        "689_inventory_recommendation_conversion.csv":
            CONVERSION_PROFILES,

        "690_inventory_recorded_movement_profiles.csv":
            MOVEMENT_PROFILES,

        "691_inventory_view_feasibility.csv":
            FEASIBILITY,

        "692_inventory_supplementary_controls.csv":
            CONTROLS,
    }

    hashes = {}

    for filename, records in reports.items():

        path = ARCHIVE / filename

        empty_fields = None

        if filename == "682_inventory_numeric_exceptions.csv":

            empty_fields = [
                "Table",
                "Column",
                "Source_Key",
                "Raw_Value",
                "Exception",
            ]

        write_csv(
            path,
            records,
            empty_fields,
        )

        hashes[filename] = sha256_file(path)

    return hashes

def publish_reports():

    sources = sorted(
        path
        for path in ARCHIVE.iterdir()
        if path.is_file()
    )

    destinations = [
        VALIDATION_ROOT / f"{RUN_ID}_{path.name}"
        for path in sources
    ]

    for destination in destinations:

        if destination.exists():
            raise FileExistsError(destination)

    created = []

    try:

        for source, destination in zip(
            sources,
            destinations,
        ):

            with destination.open("xb") as file:

                created.append(destination)
                file.write(source.read_bytes())

            if sha256_file(source) != sha256_file(destination):

                raise RuntimeError(
                    f"Publication hash mismatch: {destination}"
                )

    except Exception:

        for destination in created:

            destination.unlink(missing_ok=True)

        raise

# ============================================================
# 20. MAIN EXECUTION
# ============================================================

def main():

    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    VALIDATION_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    before = {}
    after = {}
    previous_summary_hash = None
    execution_error = None
    connection = None

    print("=" * 75)
    print("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    print("SCRIPT 37A2 - INVENTORY SUPPLEMENTARY SOURCE VALIDATION")
    print("=" * 75)

    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")
    print(f"Previous assessment: {PREVIOUS_RUN}")
    print("Database access: READ ONLY")
    print(f"Archive: {ARCHIVE}")

    try:

        print("\n[1/14] Database continuity")

        verify_sidecars()

        before = database_hashes()

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: baseline SHA256",
                expected,
                before[name],
                fatal=True,
            )

        print("\n[2/14] Historical evidence verification")

        previous_summary_hash = (
            verify_historical_evidence()
        )

        print(
            f"  Historical reports verified: {len(EVIDENCE)}"
        )

        print("\n[3/14] Production database structure")

        connection = connect_read_only()

        validate_database_structure(connection)

        print("\n[4/14] Numerical text validation")

        validate_numeric_fields(connection)

        print(
            f"  Numerical fields assessed: "
            f"{len(NUMERIC_PROFILES)}"
        )

        print("\n[5/14] Analytical grain validation")

        validate_grains(connection)

        print(
            f"  Analytical grains assessed: {len(GRAINS)}"
        )

        print("\n[6/14] Source relationship validation")

        validate_relationships(connection)

        print(
            f"  Relationships assessed: {len(RELATIONSHIPS)}"
        )

        print("\n[7/14] Date validation")

        validate_dates(connection)

        print("\n[8/14] Status and category profiling")

        profile_statuses(connection)

        print("\n[9/14] Inventory policy validation")

        validate_inventory_policies(connection)

        print("\n[10/14] Forecast version validation")

        validate_forecasts(connection)

        print("\n[11/14] Supply recommendation conversion")

        validate_recommendation_conversion(connection)

        print("\n[12/14] Recorded movement feasibility")

        validate_movements(connection)

        print("\n[13/14] Analytical view feasibility")

        assess_view_feasibility(connection)

        expected_numeric_fields = sum(
            len(fields)
            for fields in NUMERIC_FIELDS.values()
        )

        control(
            "Numerical field registry coverage",
            expected_numeric_fields,
            len(NUMERIC_PROFILES),
        )

        control(
            "Relationship registry coverage",
            len(RELATIONSHIP_REGISTRY),
            len(RELATIONSHIPS),
        )

        control(
            "Proposed analytical view registry coverage",
            25,
            len(FEASIBILITY),
        )

    except Exception as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        traceback.print_exc()

    finally:

        if connection is not None:

            connection.close()

    # Database preservation is assessed even after an error.

    print("\n[14/14] Database preservation and evidence publication")

    try:

        after = database_hashes()

        control(
            "All five databases unchanged",
            True,
            before == after and len(after) == 5,
        )

        verify_sidecars()

    except Exception as error:

        message = f"{type(error).__name__}: {error}"

        execution_error = (
            execution_error + "; " + message
            if execution_error
            else message
        )

    assessed = len(CONTROLS)

    passed = sum(
        record["Status"] == "PASS"
        for record in CONTROLS
    )

    failed = assessed - passed

    invalid_numeric = sum(
        record["Invalid_Numeric"]
        for record in NUMERIC_PROFILES
    )

    blank_numeric = sum(
        record["Blanks"]
        for record in NUMERIC_PROFILES
    )

    unmatched_keys = sum(
        record["Unmatched_Child_Keys"]
        for record in RELATIONSHIPS
    )

    ambiguous_keys = sum(
        record["Ambiguous_Child_Keys"]
        for record in RELATIONSHIPS
    )

    invalid_dates = sum(
        record["Invalid_Dates"]
        for record in DATE_PROFILES
    )

    unchanged = (
        before == after
        and len(after) == 5
    )

    assessment_passed = (
        execution_error is None
        and failed == 0
        and unchanged
        and len(FEASIBILITY) == 25
        and len(EVIDENCE) == 13
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,

        "Previous_Assessment_Run_ID": PREVIOUS_RUN,
        "Previous_Assessment_Summary_SHA256":
            previous_summary_hash,

        "Database_Access": "READ ONLY",

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Numerical_Fields_Assessed":
            len(NUMERIC_PROFILES),

        "Numerical_Cell_Positions_Assessed":
            sum(
                record["Rows"]
                for record in NUMERIC_PROFILES
            ),

        "Valid_Numerical_Values":
            sum(
                record["Valid_Numeric"]
                for record in NUMERIC_PROFILES
            ),

        "Numerical_Null_Values":
            sum(
                record["Nulls"]
                for record in NUMERIC_PROFILES
            ),

        "Invalid_Numerical_Values":
            invalid_numeric,

        "Blank_Numerical_Values":
            blank_numeric,

        "Numerical_Exception_Details_Recorded":
            len(NUMERIC_EXCEPTIONS),

        "Monetary_Fields_Assessed":
            sum(
                record["Semantic_Role"].startswith("MONETARY")
                for record in NUMERIC_PROFILES
            ),

        "Numerical_Text_Conversion_Ready": (
            assessment_passed
            and invalid_numeric == 0
            and blank_numeric == 0
        ),

        "Analytical_Grains_Assessed":
            len(GRAINS),

        "Technically_Unique_Grains":
            sum(
                record["Technical_Uniqueness"]
                for record in GRAINS
            ),

        "Relationships_Assessed":
            len(RELATIONSHIPS),

        "Relationships_With_Full_Eligible_Key_Coverage":
            sum(
                record["Technical_Key_Coverage"]
                for record in RELATIONSHIPS
            ),

        "Unmatched_Relationship_Key_Occurrences":
            unmatched_keys,

        "Ambiguous_Relationship_Key_Occurrences":
            ambiguous_keys,

        "Date_Fields_Assessed":
            len(DATE_PROFILES),

        "Invalid_Date_Values":
            invalid_dates,

        "Status_Category_Records_Profiled":
            len(STATUS_PROFILES),

        "Inventory_Policies_Assessed":
            len(POLICY_PROFILES),

        "Policies_With_Reversed_Dates":
            sum(
                record["Reversed_Effective_Dates"]
                for record in POLICY_PROFILES
            ),

        "Policies_With_Overlapping_Periods":
            sum(
                record["Overlapping_Effective_Period"]
                for record in POLICY_PROFILES
            ),

        "Policies_With_Multiple_Active_Records":
            sum(
                record["Active_Policy_Count"] > 1
                for record in POLICY_PROFILES
            ),

        "Forecast_Groups_Assessed":
            len(FORECAST_PROFILES),

        "Forecast_Groups_Without_Current_Record":
            sum(
                record["No_Current_Record"]
                for record in FORECAST_PROFILES
            ),

        "Forecast_Groups_With_Multiple_Current_Records":
            sum(
                record["Multiple_Current_Records"]
                for record in FORECAST_PROFILES
            ),

        "Supply_Recommendations_Assessed":
            len(CONVERSION_PROFILES),

        "Movement_Source_Types_Assessed":
            len({
                record["Movement_Type"]
                for record in MOVEMENT_PROFILES
            }),

        "Recorded_Movement_Source_Lines_Assessed":
            sum(
                record["Line_Records"]
                for record in MOVEMENT_PROFILES
            ),

        "Recorded_Movement_Groups_Profiled":
            len(MOVEMENT_PROFILES),

        "Proposed_SQL_Views_Assessed":
            len(FEASIBILITY),

        "Controls_Assessed": assessed,
        "Controls_Passed": passed,
        "Controls_Failed": failed,

        "Database_SHA256_Before": before,
        "Database_SHA256_After": after,

        "All_Databases_Unchanged": unchanged,

        "Source_Data_Modifications": 0,
        "Production_SQL_Definitions_Modified": False,
        "New_SQL_Views_Created": 0,
        "New_Foreign_Keys_Created": 0,

        "Relationships_Approved": 0,
        "Business_KPIs_Certified": 0,
        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,
        "Complete_Inventory_Ledger_Confirmed": False,
        "Inventory_Valuation_Approved": False,
        "Inventory_Turnover_Certified": False,
        "Inventory_Ageing_Certified": False,

        "Movement_Eligibility_Business_Approved": False,
        "Forecast_Selection_Business_Approved": False,
        "Final_SQL_Design_Approved": False,

        "Supplementary_Source_Assessment_Passed":
            assessment_passed,

        "Ready_For_Script_37B_Design_Review":
            assessment_passed,

        "Ready_For_Unconditional_SQL_Development": False,
        "Ready_For_Production_Promotion": False,

        "Execution_Error": execution_error,

        "Execution_Time_Seconds":
            round(time.perf_counter() - started, 2),

        "Run_Archive": str(ARCHIVE),
    }

    summary_path = (
        ARCHIVE
        / "693_inventory_supplementary_summary.json"
    )

    try:

        summary["Report_SHA256"] = generate_reports()

        write_json(summary_path, summary)

        if assessment_passed:

            publish_reports()

    except Exception as error:

        summary["Supplementary_Source_Assessment_Passed"] = False

        summary["Ready_For_Script_37B_Design_Review"] = False

        summary["Numerical_Text_Conversion_Ready"] = False

        summary["Execution_Error"] = (
            f"Report publication error: {error}"
        )

        assessment_passed = False

        write_json(summary_path, summary)

    print("\n" + "=" * 75)
    print("INVENTORY SUPPLEMENTARY SOURCE VALIDATION")
    print("=" * 75)

    print(
        json.dumps(
            summary,
            indent=2,
            default=str,
        )
    )

    print("\n" + "=" * 75)

    if assessment_passed:

        print("SCRIPT 37A2 COMPLETED SUCCESSFULLY.")
        print("Supplementary source assessment passed.")
        print("Ready for Script 37B design review.")
        print("Business eligibility and KPI approval remain pending.")

    else:

        print("SCRIPT 37A2 DID NOT PASS.")
        print("Review archived validation evidence.")
        print("Do not proceed to SQL development.")

    print(f"Archive: {ARCHIVE}")

    return 0 if assessment_passed else 1

if __name__ == "__main__":

    raise SystemExit(main())