
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 37B - Inventory and Warehouse Analytical SQL Development
Version 1.0
"""

import csv
import hashlib
import json
import shutil
import sqlite3
import time
import traceback

from datetime import datetime
from pathlib import Path


# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "37B"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DB_ROOT = SQL_ROOT / "Database"
DEV_ROOT = DB_ROOT / "Development"
VALIDATION = SQL_ROOT / "Validation"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

PREVIOUS_RUN = "20261212_062117_617168"

PREVIOUS_SUMMARY_HASH = (
    "483049293D5CADF64561644F50888EC769F16BFE4440BF93A49E98E0712E861F"
)

ARCHIVE = (
    DB_ROOT / "Backups"
    / "Inventory_SQL_Development_Runs"
    / RUN_ID
)

PRODUCTION = DB_ROOT / "enterprise_business_health.db"

TARGET = (
    DEV_ROOT
    / "enterprise_business_health_inventory_dev.db"
)

CANDIDATE = ARCHIVE / TARGET.name

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEV_ROOT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV_ROOT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV_ROOT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV_ROOT / "enterprise_business_health_manufacturing_dev.db",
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

CONTROLS = []
EVIDENCE = []
VIEW_INVENTORY = []
PRESERVATION = []
KEY_RESULTS = []
BENCHMARKS = []
GOVERNANCE = []
EXCEPTIONS = []

VIEWS = {}


# ============================================================
# 2. UTILITY FUNCTIONS
# ============================================================

def quote(value):
    return '"' + value.replace('"', '""') + '"'


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024), b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def database_hashes():

    return {
        name: sha256_file(path)
        for name, path in DATABASES.items()
    }


def control(name, expected, actual, fatal=False):

    passed = expected == actual

    CONTROLS.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed:

        EXCEPTIONS.append({
            "Control": name,
            "Expected": expected,
            "Actual": actual,
        })

        if fatal:

            raise RuntimeError(
                f"{name}: expected {expected}; actual {actual}"
            )

    return passed


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def connect_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.execute("PRAGMA query_only = ON")

    return connection


def check_sidecars(path):

    for suffix in ("-wal", "-journal", "-shm"):

        control(
            f"{path.name}: no {suffix}",
            False,
            Path(str(path) + suffix).exists(),
            fatal=True,
        )


def write_csv(path, records):

    fields = list(dict.fromkeys(
        key
        for record in records
        for key in record
    ))

    if not fields:
        fields = ["Status"]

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


def write_json(path, data):

    with path.open("w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            indent=2,
            default=str,
        )


def register(name, sql, key, purpose):

    if name in VIEWS:
        raise ValueError(f"Duplicate view: {name}")

    VIEWS[name] = {
        "SQL": sql.strip(),
        "Key": key,
        "Purpose": purpose,
    }


def schema_inventory(connection):

    return {
        (object_type, name): sql
        for object_type, name, sql
        in connection.execute(
            """
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
            """
        )
    }


def table_inventory(connection):

    return [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )
    ]


def view_inventory(connection):

    return [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
            """
        )
    ]


# ============================================================
# 3. HISTORICAL EVIDENCE
# ============================================================

def verify_evidence():

    path = VALIDATION / (
        PREVIOUS_RUN
        + "_693_inventory_supplementary_summary.json"
    )

    control(
        "Supplementary summary SHA256",
        PREVIOUS_SUMMARY_HASH,
        sha256_file(path),
        fatal=True,
    )

    with path.open(encoding="utf-8-sig") as file:
        summary = json.load(file)

    expected = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "37A2",
        "Controls_Assessed": 417,
        "Controls_Passed": 417,
        "Controls_Failed": 0,
        "Numerical_Fields_Assessed": 46,
        "Numerical_Cell_Positions_Assessed": 1020079,
        "Invalid_Numerical_Values": 0,
        "Blank_Numerical_Values": 0,
        "Numerical_Null_Values": 43,
        "Relationships_Assessed": 42,
        "Relationships_With_Full_Eligible_Key_Coverage": 42,
        "Unmatched_Relationship_Key_Occurrences": 0,
        "Ambiguous_Relationship_Key_Occurrences": 0,
        "Invalid_Date_Values": 0,
        "All_Databases_Unchanged": True,
        "Supplementary_Source_Assessment_Passed": True,
        "Ready_For_Script_37B_Design_Review": True,
        "Database_SHA256_After": EXPECTED_HASHES,
    }

    for field, value in expected.items():

        control(
            f"Historical summary: {field}",
            value,
            summary.get(field),
            fatal=True,
        )

    hashes = summary["Report_SHA256"]

    control(
        "Historical supplementary reports",
        13,
        len(hashes),
        fatal=True,
    )

    for filename, expected_hash in hashes.items():

        report = VALIDATION / (
            PREVIOUS_RUN + "_" + filename
        )

        actual_hash = sha256_file(report)

        control(
            f"Historical report: {filename}",
            expected_hash,
            actual_hash,
            fatal=True,
        )

        EVIDENCE.append({
            "Filename": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS",
        })


# ============================================================
# 4. MASTER DATA AND INVENTORY POLICY
# ============================================================

def register_master_views():

    # --------------------------------------------------------
    # VIEW 1: ITEM MASTER
    # --------------------------------------------------------

    register(
        "vw_inv_item",
        """
        SELECT
            ItemID,
            ItemCode,
            ItemName,
            ItemGroup,
            ItemType,
            UnitOfMeasure,
            SupplyMode,
            LifecycleStatus,
            IsActive,

            CAST(
                ROUND(CAST(StandardCost AS REAL) * 100)
                AS INTEGER
            ) AS StandardCostMinor,

            CASE
                WHEN ListPrice IS NULL THEN NULL
                ELSE CAST(
                    ROUND(CAST(ListPrice AS REAL) * 100)
                    AS INTEGER
                )
            END AS ListPriceMinor,

            ProductionLeadTimeDays,

            CASE
                WHEN ItemType IN (
                    'Finished Good',
                    'Purchased Material'
                )
                THEN 1 ELSE 0
            END AS PhysicalInventoryCandidateFlag,

            CASE
                WHEN ItemType = 'Service'
                THEN 1 ELSE 0
            END AS ServiceItemFlag,

            CASE
                WHEN ItemType = 'Capex'
                THEN 1 ELSE 0
            END AS CapitalItemFlag

        FROM Item
        """,
        ["ItemID"],
        "Item master and proposed physical inventory classification",
    )

    # --------------------------------------------------------
    # VIEW 2: WAREHOUSE MASTER
    # --------------------------------------------------------

    register(
        "vw_inv_warehouse",
        """
        SELECT
            WarehouseID,
            WarehouseName,
            Address,
            City,
            State,
            ManagerID
        FROM Warehouse
        """,
        ["WarehouseID"],
        "Warehouse master",
    )

    # --------------------------------------------------------
    # VIEW 3: INVENTORY POLICY
    # --------------------------------------------------------

    register(
        "vw_inv_policy",
        """
        SELECT
            p.InventoryPolicyID,
            p.ItemID,
            p.WarehouseID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            p.PlanningGroup,
            p.PolicyType,

            CAST(p.SafetyStockQuantity AS REAL)
                AS SafetyStockQuantity,

            CAST(p.ReorderPointQuantity AS REAL)
                AS ReorderPointQuantity,

            CAST(p.ReorderQuantity AS REAL)
                AS ReorderQuantity,

            p.TargetDaysSupply,
            p.PlanningLeadTimeDays,
            p.PlannerEmployeeID,
            p.BuyerEmployeeID,
            p.EffectiveStartDate,
            p.EffectiveEndDate,
            p.IsActive,

            CASE
                WHEN CAST(p.ReorderPointQuantity AS REAL)
                   < CAST(p.SafetyStockQuantity AS REAL)
                THEN 1 ELSE 0
            END AS ReorderBelowSafetyFlag

        FROM InventoryPolicy AS p

        LEFT JOIN vw_inv_item AS i
            ON p.ItemID = i.ItemID
        """,
        ["InventoryPolicyID"],
        "Inventory policy thresholds and effective dates",
    )

    # --------------------------------------------------------
    # VIEW 4: INVENTORY POLICY COVERAGE
    # --------------------------------------------------------

    register(
        "vw_inv_policy_coverage",
        """
        WITH policy_counts AS (

            SELECT
                ItemID,
                WarehouseID,
                COUNT(*) AS PolicyRecords,

                SUM(
                    CASE WHEN IsActive = 1
                         THEN 1 ELSE 0 END
                ) AS ActivePolicyRecords

            FROM vw_inv_policy

            GROUP BY ItemID, WarehouseID
        )

        SELECT
            i.ItemID,
            w.WarehouseID,
            i.ItemType,
            i.UnitOfMeasure,
            i.IsActive AS ItemIsActive,
            i.PhysicalInventoryCandidateFlag,

            COALESCE(p.PolicyRecords, 0)
                AS PolicyRecords,

            COALESCE(p.ActivePolicyRecords, 0)
                AS ActivePolicyRecords,

            CASE
                WHEN COALESCE(p.ActivePolicyRecords, 0) > 0
                THEN 1 ELSE 0
            END AS ActivePolicyPresentFlag,

            CASE
                WHEN i.IsActive = 1
                 AND i.PhysicalInventoryCandidateFlag = 1
                THEN 1 ELSE 0
            END AS ProposedCoverageDenominatorFlag

        FROM vw_inv_item AS i

        CROSS JOIN vw_inv_warehouse AS w

        LEFT JOIN policy_counts AS p
            ON i.ItemID = p.ItemID
           AND w.WarehouseID = p.WarehouseID
        """,
        ["ItemID", "WarehouseID"],
        "Policy coverage across candidate item-warehouse combinations",
    )


# ============================================================
# 5. DEMAND AND SUPPLY PLANNING
# ============================================================

def register_planning_views():

    # --------------------------------------------------------
    # VIEW 5: DEMAND FORECAST
    # --------------------------------------------------------

    register(
        "vw_inv_demand_forecast",
        """
        SELECT
            f.DemandForecastID,
            f.ItemID,
            f.WarehouseID,
            i.UnitOfMeasure,
            i.ItemType,
            i.PhysicalInventoryCandidateFlag,
            f.ForecastWeekStartDate,
            f.ForecastWeekEndDate,

            CAST(f.BaselineForecastQuantity AS REAL)
                AS BaselineForecastQuantity,

            CAST(f.ForecastQuantity AS REAL)
                AS ForecastQuantity,

            CAST(f.ForecastQuantity AS REAL)
            - CAST(f.BaselineForecastQuantity AS REAL)
                AS ForecastAdjustmentQuantity,

            f.ForecastMethod,
            f.ForecastVersion,
            f.PlannerEmployeeID,
            f.ApprovedByEmployeeID,
            f.ApprovedDate,
            f.IsCurrent,

            CASE
                WHEN f.ApprovedDate IS NOT NULL
                 AND TRIM(f.ApprovedDate) <> ''
                THEN 1 ELSE 0
            END AS ApprovalDateRecordedFlag

        FROM DemandForecast AS f

        LEFT JOIN vw_inv_item AS i
            ON f.ItemID = i.ItemID
        """,
        ["DemandForecastID"],
        "Forecast detail with current and recorded approval indicators",
    )

    # --------------------------------------------------------
    # VIEW 6: WEEKLY FORECAST
    # --------------------------------------------------------

    register(
        "vw_inv_forecast_weekly",
        """
        SELECT
            ItemID,
            WarehouseID,
            ForecastWeekStartDate,
            UnitOfMeasure,

            COUNT(*) AS CurrentForecastRecords,

            SUM(BaselineForecastQuantity)
                AS BaselineForecastQuantity,

            SUM(ForecastQuantity)
                AS ForecastQuantity,

            SUM(ForecastAdjustmentQuantity)
                AS ForecastAdjustmentQuantity,

            SUM(ApprovalDateRecordedFlag)
                AS RecordsWithApprovalDate

        FROM vw_inv_demand_forecast

        WHERE IsCurrent = 1

        GROUP BY
            ItemID,
            WarehouseID,
            ForecastWeekStartDate,
            UnitOfMeasure
        """,
        ["ItemID", "WarehouseID", "ForecastWeekStartDate"],
        "Current weekly forecast at item-warehouse-week grain",
    )

    # --------------------------------------------------------
    # VIEW 7: MATERIAL REQUIREMENTS
    # --------------------------------------------------------

    register(
        "vw_inv_material_requirement",
        """
        SELECT
            m.MaterialRequirementPlanID,
            m.ParentItemID,
            m.ComponentItemID,
            m.WarehouseID,
            i.UnitOfMeasure,
            m.BucketWeekStartDate,
            m.BucketWeekEndDate,
            m.SupplyPlanRecommendationID,

            CAST(m.GrossRequirementQuantity AS REAL)
                AS GrossRequirementQuantity,

            CAST(m.ScheduledSupplyQuantity AS REAL)
                AS ScheduledSupplyQuantity,

            CAST(m.ProjectedAvailableQuantity AS REAL)
                AS ProjectedAvailableQuantity,

            CAST(m.NetRequirementQuantity AS REAL)
                AS NetRequirementQuantity,

            CAST(m.RecommendedOrderQuantity AS REAL)
                AS RecommendedOrderQuantity,

            CASE
                WHEN CAST(m.ProjectedAvailableQuantity AS REAL) < 0
                THEN 1 ELSE 0
            END AS NegativeProjectedAvailabilityFlag

        FROM MaterialRequirementPlan AS m

        LEFT JOIN vw_inv_item AS i
            ON m.ComponentItemID = i.ItemID
        """,
        ["MaterialRequirementPlanID"],
        "Material requirement detail; projected balances are non-additive",
    )

    # --------------------------------------------------------
    # VIEW 8: SUPPLY RECOMMENDATIONS
    # --------------------------------------------------------

    register(
        "vw_inv_supply_recommendation",
        """
        SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            i.UnitOfMeasure,
            i.ItemType,
            i.PhysicalInventoryCandidateFlag,
            s.RecommendationDate,
            s.BucketWeekStartDate,
            s.BucketWeekEndDate,
            s.RecommendationType,
            s.PriorityCode,
            s.SupplyMode,

            CAST(s.GrossRequirementQuantity AS REAL)
                AS GrossRequirementQuantity,

            CAST(s.ProjectedAvailableQuantity AS REAL)
                AS ProjectedAvailableQuantity,

            CAST(s.NetRequirementQuantity AS REAL)
                AS NetRequirementQuantity,

            CAST(s.RecommendedOrderQuantity AS REAL)
                AS RecommendedOrderQuantity,

            s.NeedByDate,
            s.ReleaseByDate,
            s.RecommendationStatus,
            s.DriverType,
            s.PlannerEmployeeID,
            s.ConvertedDocumentType,
            s.ConvertedDocumentID,

            CASE
                WHEN s.RecommendationStatus = 'Converted'
                THEN 1 ELSE 0
            END AS RecordedConvertedFlag,

            CASE
                WHEN s.PriorityCode = 'Expedite'
                THEN 1 ELSE 0
            END AS ExpediteFlag

        FROM SupplyPlanRecommendation AS s

        LEFT JOIN vw_inv_item AS i
            ON s.ItemID = i.ItemID
        """,
        ["SupplyPlanRecommendationID"],
        "Supply planning recommendations at original record grain",
    )

    # --------------------------------------------------------
    # VIEW 9: PROJECTED SHORTAGE
    # --------------------------------------------------------

    register(
        "vw_inv_projected_shortage",
        """
        SELECT
            SupplyPlanRecommendationID,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            BucketWeekStartDate,
            RecommendationStatus,
            PhysicalInventoryCandidateFlag,
            ProjectedAvailableQuantity,
            NetRequirementQuantity,

            CASE
                WHEN ProjectedAvailableQuantity < 0
                THEN 1 ELSE 0
            END AS NegativeProjectedAvailabilityFlag,

            CASE
                WHEN NetRequirementQuantity > 0
                THEN 1 ELSE 0
            END AS PositiveNetRequirementFlag,

            CASE
                WHEN ProjectedAvailableQuantity IS NULL
                THEN NULL
                WHEN ProjectedAvailableQuantity < 0
                THEN -ProjectedAvailableQuantity
                ELSE 0
            END AS ProjectedShortageQuantity

        FROM vw_inv_supply_recommendation
        """,
        ["SupplyPlanRecommendationID"],
        "Projected shortage exposure, not observed physical stockouts",
    )

    # --------------------------------------------------------
    # VIEW 10: REPLENISHMENT PRIORITY
    # --------------------------------------------------------

    register(
        "vw_inv_replenishment_priority",
        """
        SELECT
            SupplyPlanRecommendationID,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            RecommendationDate,
            RecommendationType,
            RecommendationStatus,
            PriorityCode,
            RecommendedOrderQuantity,
            NeedByDate,
            ReleaseByDate,
            ExpediteFlag,

            CASE
                WHEN RecommendationStatus = 'Planned'
                THEN 1 ELSE 0
            END AS PlannedRecommendationFlag,

            CASE
                WHEN RecommendationStatus = 'Planned'
                 AND ExpediteFlag = 1
                THEN 1 ELSE 0
            END AS PlannedExpediteFlag,

            CASE
                WHEN julianday(NeedByDate) IS NULL
                  OR julianday(ReleaseByDate) IS NULL
                THEN NULL

                ELSE CAST(
                    julianday(NeedByDate)
                    - julianday(ReleaseByDate)
                    AS INTEGER
                )
            END AS PlannedReleaseLeadDays

        FROM vw_inv_supply_recommendation
        """,
        ["SupplyPlanRecommendationID"],
        "Recorded replenishment priority and planned release timing",
    )

    # --------------------------------------------------------
    # VIEW 11: RECOMMENDATION CONVERSION
    # --------------------------------------------------------

    register(
        "vw_inv_recommendation_conversion",
        """
        WITH requisition_links AS (

            SELECT
                SupplyPlanRecommendationID,
                COUNT(*) AS LinkedRequisitionRecords

            FROM PurchaseRequisition

            WHERE SupplyPlanRecommendationID IS NOT NULL

            GROUP BY SupplyPlanRecommendationID
        ),

        work_order_links AS (

            SELECT
                SupplyPlanRecommendationID,
                COUNT(*) AS LinkedWorkOrderRecords

            FROM WorkOrder

            WHERE SupplyPlanRecommendationID IS NOT NULL

            GROUP BY SupplyPlanRecommendationID
        )

        SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            s.RecommendationType,
            s.RecommendationStatus,
            s.ConvertedDocumentType,
            s.ConvertedDocumentID,
            s.RecordedConvertedFlag,

            CASE
                WHEN r.RequisitionID IS NOT NULL
                  OR w.WorkOrderID IS NOT NULL
                THEN 1 ELSE 0
            END AS TypedDocumentMatchFlag,

            CASE
                WHEN r.SupplyPlanRecommendationID =
                     s.SupplyPlanRecommendationID

                  OR w.SupplyPlanRecommendationID =
                     s.SupplyPlanRecommendationID

                THEN 1 ELSE 0
            END AS ReverseReferenceMatchFlag,

            COALESCE(rl.LinkedRequisitionRecords, 0)
                AS LinkedRequisitionRecords,

            COALESCE(wl.LinkedWorkOrderRecords, 0)
                AS LinkedWorkOrderRecords,

            CASE
                WHEN s.RecordedConvertedFlag = 1
                 AND (
                    r.SupplyPlanRecommendationID =
                    s.SupplyPlanRecommendationID

                    OR w.SupplyPlanRecommendationID =
                    s.SupplyPlanRecommendationID
                 )
                THEN 1 ELSE 0
            END AS TechnicallyLinkedConversionFlag

        FROM vw_inv_supply_recommendation AS s

        LEFT JOIN PurchaseRequisition AS r
            ON s.ConvertedDocumentType = 'PurchaseRequisition'
           AND s.ConvertedDocumentID = r.RequisitionID

        LEFT JOIN WorkOrder AS w
            ON s.ConvertedDocumentType = 'WorkOrder'
           AND s.ConvertedDocumentID = w.WorkOrderID

        LEFT JOIN requisition_links AS rl
            ON s.SupplyPlanRecommendationID =
               rl.SupplyPlanRecommendationID

        LEFT JOIN work_order_links AS wl
            ON s.SupplyPlanRecommendationID =
               wl.SupplyPlanRecommendationID
        """,
        ["SupplyPlanRecommendationID"],
        "Typed document conversion and reverse-reference validation",
    )


# ============================================================
# 6. WAREHOUSE OPERATIONAL VIEWS
# ============================================================

def register_movement_views():

    # --------------------------------------------------------
    # VIEW 12: GOODS RECEIPT HEADER
    # --------------------------------------------------------

    register(
        "vw_inv_goods_receipt",
        """
        SELECT
            GoodsReceiptID,
            ReceiptNumber,
            ReceiptDate,
            PurchaseOrderID,
            WarehouseID,
            ReceivedByEmployeeID,
            Status,

            CASE
                WHEN Status IN (
                    'Received',
                    'Partially Received'
                )
                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag

        FROM GoodsReceipt
        """,
        ["GoodsReceiptID"],
        "Purchase receipt headers and proposed movement eligibility",
    )

    # --------------------------------------------------------
    # VIEWS 13-17: STANDARDIZED MOVEMENT DETAIL
    # --------------------------------------------------------

    definitions = [

        {
            "View": "vw_inv_goods_receipt_line",
            "Header": "GoodsReceipt",
            "Line": "GoodsReceiptLine",
            "HeaderKey": "GoodsReceiptID",
            "LineKey": "GoodsReceiptLineID",
            "Date": "ReceiptDate",
            "Quantity": "QuantityReceived",
            "Cost": "ExtendedStandardCost",
            "Type": "PURCHASE_RECEIPT",
            "Direction": "INBOUND",
            "Status": "'Received', 'Partially Received'",
        },

        {
            "View": "vw_inv_production_receipt",
            "Header": "ProductionCompletion",
            "Line": "ProductionCompletionLine",
            "HeaderKey": "ProductionCompletionID",
            "LineKey": "ProductionCompletionLineID",
            "Date": "CompletionDate",
            "Quantity": "QuantityCompleted",
            "Cost": "ExtendedStandardTotalCost",
            "Type": "PRODUCTION_RECEIPT",
            "Direction": "INBOUND",
            "Status": "'Completed'",
        },

        {
            "View": "vw_inv_material_issue",
            "Header": "MaterialIssue",
            "Line": "MaterialIssueLine",
            "HeaderKey": "MaterialIssueID",
            "LineKey": "MaterialIssueLineID",
            "Date": "IssueDate",
            "Quantity": "QuantityIssued",
            "Cost": "ExtendedStandardCost",
            "Type": "MATERIAL_ISSUE",
            "Direction": "OUTBOUND",
            "Status": "'Issued'",
        },

        {
            "View": "vw_inv_shipment",
            "Header": "Shipment",
            "Line": "ShipmentLine",
            "HeaderKey": "ShipmentID",
            "LineKey": "ShipmentLineID",
            "Date": "ShipmentDate",
            "Quantity": "QuantityShipped",
            "Cost": "ExtendedStandardCost",
            "Type": "CUSTOMER_SHIPMENT",
            "Direction": "OUTBOUND",
            "Status": "'Delivered', 'In Transit'",
        },

        {
            "View": "vw_inv_sales_return",
            "Header": "SalesReturn",
            "Line": "SalesReturnLine",
            "HeaderKey": "SalesReturnID",
            "LineKey": "SalesReturnLineID",
            "Date": "ReturnDate",
            "Quantity": "QuantityReturned",
            "Cost": "ExtendedStandardCost",
            "Type": "CUSTOMER_RETURN",
            "Direction": "RETURN_UNCONFIRMED",
            "Status": "'Credited', 'Refunded'",
        },
    ]

    for d in definitions:

        sql = f"""
        SELECT
            l.{d['LineKey']} AS SourceLineID,
            h.{d['HeaderKey']} AS SourceHeaderID,

            '{d['Type']}' AS MovementType,
            '{d['Direction']}' AS MovementDirection,

            h.{d['Date']} AS MovementDate,

            SUBSTR(h.{d['Date']}, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.{d['Quantity']} AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.{d['Cost']} AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ({d['Status']})
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.{d['HeaderKey']} IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.{d['Quantity']} IS NOT NULL
                 AND julianday(h.{d['Date']}) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN '{d['Type']}' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM {d['Line']} AS l

        LEFT JOIN {d['Header']} AS h
            ON l.{d['HeaderKey']} = h.{d['HeaderKey']}

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID
        """

        register(
            d["View"],
            sql,
            ["SourceLineID"],
            "Recorded " + d["Type"].lower() + " line detail",
        )

    # --------------------------------------------------------
    # VIEW 18: RECORDED MOVEMENT UNION
    # --------------------------------------------------------

    movement_views = [
        d["View"] for d in definitions
    ]

    union_sql = "\nUNION ALL\n".join(
        f"SELECT * FROM {name}"
        for name in movement_views
    )

    register(
        "vw_inv_recorded_movement",
        f"""
        SELECT
            MovementType || ':' || SourceLineID
                AS MovementEventID,

            movement.*,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'INBOUND'
                THEN RecordedQuantity
                ELSE 0
            END AS ProposedInboundQuantity,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'OUTBOUND'
                THEN RecordedQuantity
                ELSE 0
            END AS ProposedOutboundQuantity,

            CASE
                WHEN ProposedMovementEligibleFlag = 1
                 AND MovementDirection = 'RETURN_UNCONFIRMED'
                THEN RecordedQuantity
                ELSE 0
            END AS RecordedReturnQuantity

        FROM (
            {union_sql}
        ) AS movement
        """,
        ["MovementEventID"],
        "Unified recorded events; not a complete inventory ledger",
    )

    # --------------------------------------------------------
    # VIEW 19: MONTHLY MOVEMENT
    # --------------------------------------------------------

    register(
        "vw_inv_monthly_movement",
        """
        SELECT
            MovementMonth,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            MovementType,

            COUNT(*) AS RecordedMovementLines,

            SUM(ProposedMovementEligibleFlag)
                AS ProposedEligibleLines,

            SUM(RecordedQuantity)
                AS RecordedQuantity,

            SUM(RecordedStandardCostMinor)
                AS RecordedStandardCostMinor,

            SUM(ProposedInboundQuantity)
                AS ProposedInboundQuantity,

            SUM(ProposedOutboundQuantity)
                AS ProposedOutboundQuantity,

            SUM(RecordedReturnQuantity)
                AS RecordedReturnQuantity

        FROM vw_inv_recorded_movement

        GROUP BY
            MovementMonth,
            ItemID,
            WarehouseID,
            UnitOfMeasure,
            MovementType
        """,
        [
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType",
        ],
        "Monthly movement totals by item, warehouse, unit and type",
    )

    # --------------------------------------------------------
    # VIEW 20: ITEM-WAREHOUSE MOVEMENT
    # --------------------------------------------------------

    register(
        "vw_inv_item_warehouse_movement",
        """
        SELECT
            ItemID,
            WarehouseID,
            UnitOfMeasure,

            COUNT(*) AS RecordedMovementLines,

            SUM(ProposedMovementEligibleFlag)
                AS ProposedEligibleLines,

            SUM(ProposedInboundQuantity)
                AS ProposedInboundQuantity,

            SUM(ProposedOutboundQuantity)
                AS ProposedOutboundQuantity,

            SUM(RecordedReturnQuantity)
                AS RecordedReturnQuantity,

            SUM(ProposedInboundQuantity)
            - SUM(ProposedOutboundQuantity)
                AS RecordedNetFlowExcludingReturns,

            SUM(RecordedStandardCostMinor)
                AS GrossRecordedMovementCostMinor

        FROM vw_inv_recorded_movement

        GROUP BY
            ItemID,
            WarehouseID,
            UnitOfMeasure
        """,
        ["ItemID", "WarehouseID", "UnitOfMeasure"],
        "Recorded item-warehouse flows; not ending inventory",
    )


# ============================================================
# 7. PERFORMANCE ANALYTICS
# ============================================================

def register_performance_views():

    # --------------------------------------------------------
    # VIEW 21: INVENTORY POLICY RISK
    # --------------------------------------------------------

    register(
        "vw_inv_policy_risk",
        """
        SELECT
            s.SupplyPlanRecommendationID,
            s.ItemID,
            s.WarehouseID,
            s.UnitOfMeasure,
            s.BucketWeekStartDate,
            s.RecommendationStatus,
            s.ProjectedAvailableQuantity,
            p.InventoryPolicyID,
            p.SafetyStockQuantity,
            p.ReorderPointQuantity,

            CASE
                WHEN p.InventoryPolicyID IS NOT NULL
                THEN 1 ELSE 0
            END AS EffectivePolicyMatchFlag,

            CASE
                WHEN p.InventoryPolicyID IS NULL
                  OR s.ProjectedAvailableQuantity IS NULL
                  OR p.SafetyStockQuantity IS NULL
                THEN NULL

                WHEN s.ProjectedAvailableQuantity
                   < p.SafetyStockQuantity
                THEN 1 ELSE 0
            END AS ProjectedBelowSafetyStockFlag,

            CASE
                WHEN p.InventoryPolicyID IS NULL
                  OR s.ProjectedAvailableQuantity IS NULL
                  OR p.ReorderPointQuantity IS NULL
                THEN NULL

                WHEN s.ProjectedAvailableQuantity
                   < p.ReorderPointQuantity
                THEN 1 ELSE 0
            END AS ProjectedBelowReorderPointFlag

        FROM vw_inv_supply_recommendation AS s

        LEFT JOIN vw_inv_policy AS p
            ON s.ItemID = p.ItemID
           AND s.WarehouseID = p.WarehouseID

           AND date(s.BucketWeekStartDate)
               >= date(p.EffectiveStartDate)

           AND (
                p.EffectiveEndDate IS NULL
                OR TRIM(p.EffectiveEndDate) = ''

                OR date(s.BucketWeekStartDate)
                   <= date(p.EffectiveEndDate)
           )
        """,
        ["SupplyPlanRecommendationID"],
        "Projected availability compared with date-effective policy",
    )

    # --------------------------------------------------------
    # VIEW 22: PLANNING PERFORMANCE
    # --------------------------------------------------------

    register(
        "vw_inv_planning_performance",
        """
        WITH forecast AS (

            SELECT
                ItemID,
                WarehouseID,
                ForecastWeekStartDate AS PlanningWeek,
                COUNT(*) AS ForecastGroups,
                SUM(ForecastQuantity) AS ForecastQuantity

            FROM vw_inv_forecast_weekly

            GROUP BY
                ItemID,
                WarehouseID,
                ForecastWeekStartDate
        ),

        recommendation AS (

            SELECT
                ItemID,
                WarehouseID,
                BucketWeekStartDate AS PlanningWeek,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(ExpediteFlag)
                    AS ExpediteRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY
                ItemID,
                WarehouseID,
                BucketWeekStartDate
        ),

        keys AS (

            SELECT
                ItemID,
                WarehouseID,
                PlanningWeek
            FROM forecast

            UNION

            SELECT
                ItemID,
                WarehouseID,
                PlanningWeek
            FROM recommendation
        )

        SELECT
            k.ItemID,
            k.WarehouseID,
            k.PlanningWeek,
            i.UnitOfMeasure,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            f.ForecastQuantity,

            COALESCE(r.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(r.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(r.ExpediteRecords, 0)
                AS ExpediteRecords,

            COALESCE(r.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords,

            CASE
                WHEN r.RecommendationRecords > 0

                THEN 1.0 * r.ConvertedRecords
                     / r.RecommendationRecords

                ELSE NULL
            END AS RecordedConversionRate

        FROM keys AS k

        LEFT JOIN forecast AS f
            ON k.ItemID = f.ItemID
           AND k.WarehouseID = f.WarehouseID
           AND k.PlanningWeek = f.PlanningWeek

        LEFT JOIN recommendation AS r
            ON k.ItemID = r.ItemID
           AND k.WarehouseID = r.WarehouseID
           AND k.PlanningWeek = r.PlanningWeek

        LEFT JOIN vw_inv_item AS i
            ON k.ItemID = i.ItemID
        """,
        ["ItemID", "WarehouseID", "PlanningWeek"],
        "Preaggregated weekly planning activity without fan-out",
    )

    # --------------------------------------------------------
    # VIEW 23: WAREHOUSE PERFORMANCE
    # --------------------------------------------------------

    register(
        "vw_inv_warehouse_performance",
        """
        WITH movement AS (

            SELECT
                WarehouseID,

                COUNT(*) AS MovementLines,

                COUNT(DISTINCT ItemID)
                    AS DistinctMovementItems,

                SUM(ProposedMovementEligibleFlag)
                    AS ProposedEligibleLines,

                SUM(
                    CASE WHEN MovementDirection = 'INBOUND'
                         THEN 1 ELSE 0 END
                ) AS InboundLines,

                SUM(
                    CASE WHEN MovementDirection = 'OUTBOUND'
                         THEN 1 ELSE 0 END
                ) AS OutboundLines,

                SUM(
                    CASE
                        WHEN MovementType = 'CUSTOMER_RETURN'
                        THEN 1 ELSE 0
                    END
                ) AS ReturnLines

            FROM vw_inv_recorded_movement

            GROUP BY WarehouseID
        ),

        policy AS (

            SELECT
                WarehouseID,

                SUM(ProposedCoverageDenominatorFlag)
                    AS CandidateCoverageCombinations,

                SUM(
                    CASE
                        WHEN ProposedCoverageDenominatorFlag = 1
                         AND ActivePolicyPresentFlag = 1
                        THEN 1 ELSE 0
                    END
                ) AS CoveredCandidateCombinations

            FROM vw_inv_policy_coverage

            GROUP BY WarehouseID
        )

        SELECT
            w.WarehouseID,
            w.WarehouseName,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.DistinctMovementItems, 0)
                AS DistinctMovementItems,

            COALESCE(m.ProposedEligibleLines, 0)
                AS ProposedEligibleLines,

            COALESCE(m.InboundLines, 0)
                AS InboundLines,

            COALESCE(m.OutboundLines, 0)
                AS OutboundLines,

            COALESCE(m.ReturnLines, 0)
                AS ReturnLines,

            COALESCE(p.CandidateCoverageCombinations, 0)
                AS CandidateCoverageCombinations,

            COALESCE(p.CoveredCandidateCombinations, 0)
                AS CoveredCandidateCombinations,

            CASE
                WHEN p.CandidateCoverageCombinations > 0

                THEN 1.0 * p.CoveredCandidateCombinations
                     / p.CandidateCoverageCombinations

                ELSE NULL
            END AS ProposedPolicyCoverageRate

        FROM vw_inv_warehouse AS w

        LEFT JOIN movement AS m
            ON w.WarehouseID = m.WarehouseID

        LEFT JOIN policy AS p
            ON w.WarehouseID = p.WarehouseID
        """,
        ["WarehouseID"],
        "Warehouse activity and proposed policy coverage",
    )

    # --------------------------------------------------------
    # VIEW 24: ITEM PERFORMANCE
    # --------------------------------------------------------

    register(
        "vw_inv_item_performance",
        """
        WITH movement AS (

            SELECT
                ItemID,
                COUNT(*) AS MovementLines,

                SUM(ProposedInboundQuantity)
                    AS ProposedInboundQuantity,

                SUM(ProposedOutboundQuantity)
                    AS ProposedOutboundQuantity,

                SUM(RecordedReturnQuantity)
                    AS RecordedReturnQuantity

            FROM vw_inv_recorded_movement

            GROUP BY ItemID
        ),

        forecast AS (

            SELECT
                ItemID,
                COUNT(*) AS ForecastGroups,
                SUM(ForecastQuantity) AS ForecastQuantity

            FROM vw_inv_forecast_weekly

            GROUP BY ItemID
        ),

        planning AS (

            SELECT
                ItemID,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY ItemID
        )

        SELECT
            i.ItemID,
            i.ItemName,
            i.ItemGroup,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.ProposedInboundQuantity, 0)
                AS ProposedInboundQuantity,

            COALESCE(m.ProposedOutboundQuantity, 0)
                AS ProposedOutboundQuantity,

            COALESCE(m.RecordedReturnQuantity, 0)
                AS RecordedReturnQuantity,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            f.ForecastQuantity,

            COALESCE(p.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(p.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(p.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords

        FROM vw_inv_item AS i

        LEFT JOIN movement AS m
            ON i.ItemID = m.ItemID

        LEFT JOIN forecast AS f
            ON i.ItemID = f.ItemID

        LEFT JOIN planning AS p
            ON i.ItemID = p.ItemID
        """,
        ["ItemID"],
        "Item-level planning and recorded movement performance",
    )

    # --------------------------------------------------------
    # VIEW 25: MONTHLY PERFORMANCE
    # --------------------------------------------------------

    register(
        "vw_inv_monthly_performance",
        """
        WITH movement AS (

            SELECT
                MovementMonth AS ReportingMonth,

                COUNT(*) AS MovementLines,

                SUM(ProposedMovementEligibleFlag)
                    AS ProposedEligibleLines,

                SUM(
                    CASE WHEN MovementDirection = 'INBOUND'
                         THEN 1 ELSE 0 END
                ) AS InboundLines,

                SUM(
                    CASE WHEN MovementDirection = 'OUTBOUND'
                         THEN 1 ELSE 0 END
                ) AS OutboundLines,

                SUM(
                    CASE
                        WHEN MovementType = 'CUSTOMER_RETURN'
                        THEN 1 ELSE 0
                    END
                ) AS ReturnLines

            FROM vw_inv_recorded_movement

            GROUP BY MovementMonth
        ),

        forecast AS (

            SELECT
                SUBSTR(ForecastWeekStartDate, 1, 7)
                    AS ReportingMonth,

                COUNT(*) AS ForecastGroups

            FROM vw_inv_forecast_weekly

            GROUP BY
                SUBSTR(ForecastWeekStartDate, 1, 7)
        ),

        planning AS (

            SELECT
                SUBSTR(BucketWeekStartDate, 1, 7)
                    AS ReportingMonth,

                COUNT(*) AS RecommendationRecords,

                SUM(RecordedConvertedFlag)
                    AS ConvertedRecords,

                SUM(ExpediteFlag)
                    AS ExpediteRecords,

                SUM(
                    CASE
                        WHEN ProjectedAvailableQuantity < 0
                        THEN 1 ELSE 0
                    END
                ) AS NegativeProjectionRecords

            FROM vw_inv_supply_recommendation

            GROUP BY
                SUBSTR(BucketWeekStartDate, 1, 7)
        ),

        months AS (

            SELECT ReportingMonth FROM movement

            UNION

            SELECT ReportingMonth FROM forecast

            UNION

            SELECT ReportingMonth FROM planning
        )

        SELECT
            k.ReportingMonth,

            COALESCE(m.MovementLines, 0)
                AS MovementLines,

            COALESCE(m.ProposedEligibleLines, 0)
                AS ProposedEligibleLines,

            COALESCE(m.InboundLines, 0)
                AS InboundLines,

            COALESCE(m.OutboundLines, 0)
                AS OutboundLines,

            COALESCE(m.ReturnLines, 0)
                AS ReturnLines,

            COALESCE(f.ForecastGroups, 0)
                AS ForecastGroups,

            COALESCE(p.RecommendationRecords, 0)
                AS RecommendationRecords,

            COALESCE(p.ConvertedRecords, 0)
                AS ConvertedRecords,

            COALESCE(p.ExpediteRecords, 0)
                AS ExpediteRecords,

            COALESCE(p.NegativeProjectionRecords, 0)
                AS NegativeProjectionRecords,

            CASE
                WHEN p.RecommendationRecords > 0

                THEN 1.0 * p.ConvertedRecords
                     / p.RecommendationRecords

                ELSE NULL
            END AS RecordedConversionRate

        FROM months AS k

        LEFT JOIN movement AS m
            ON k.ReportingMonth = m.ReportingMonth

        LEFT JOIN forecast AS f
            ON k.ReportingMonth = f.ReportingMonth

        LEFT JOIN planning AS p
            ON k.ReportingMonth = p.ReportingMonth
        """,
        ["ReportingMonth"],
        "Monthly operational and planning record-count indicators",
    )


# ============================================================
# 8. SQL VIEW DEVELOPMENT
# ============================================================

def build_registry():

    register_master_views()
    register_planning_views()
    register_movement_views()
    register_performance_views()

    control(
        "Inventory analytical view registry",
        25,
        len(VIEWS),
        fatal=True,
    )


def create_views(connection):

    connection.execute("BEGIN IMMEDIATE")

    try:

        for index, (name, definition) in enumerate(
            VIEWS.items(),
            start=1,
        ):

            sql = (
                f"CREATE VIEW {quote(name)} AS\n"
                + definition["SQL"]
            )

            connection.execute(sql)

            print(
                f"  [{index:02d}/25] Created {name}"
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise


def export_sql_definitions():

    path = ARCHIVE / (
        "694_inventory_analytical_sql_definitions.sql"
    )

    with path.open("w", encoding="utf-8") as file:

        file.write(
            "-- INVENTORY AND WAREHOUSE ANALYTICAL VIEWS\n"
            f"-- Run ID: {RUN_ID}\n"
            "-- Development SQL only\n\n"
        )

        for name, definition in VIEWS.items():

            file.write(
                f"-- {definition['Purpose']}\n"
                f"CREATE VIEW {quote(name)} AS\n"
                f"{definition['SQL']};\n\n"
            )


# ============================================================
# 9. SOURCE AND EXISTING VIEW PRESERVATION
# ============================================================

def digest_query(connection, name, object_type):

    if object_type == "table":

        columns = list(connection.execute(
            f"PRAGMA table_info({quote(name)})"
        ))

        primary_keys = [
            row[1]
            for row in sorted(
                (r for r in columns if r[5] > 0),
                key=lambda r: r[5],
            )
        ]

        order = (
            ", ".join(quote(k) for k in primary_keys)
            if primary_keys else "rowid"
        )

        sql = (
            f"SELECT * FROM {quote(name)} "
            f"ORDER BY {order}"
        )

    else:

        column_count = len(
            connection.execute(
                f"SELECT * FROM {quote(name)} LIMIT 0"
            ).description
        )

        order = ", ".join(
            str(i)
            for i in range(1, column_count + 1)
        )

        sql = (
            f"SELECT * FROM {quote(name)} "
            f"ORDER BY {order}"
        )

    digest = hashlib.sha256()

    cursor = connection.execute(sql)

    columns = [
        field[0]
        for field in cursor.description
    ]

    digest.update(
        json.dumps(columns).encode("utf-8")
    )

    rows = 0

    for row in cursor:

        normalized = []

        for value in row:

            if isinstance(value, bytes):

                normalized.append(
                    ["BLOB", value.hex()]
                )

            elif isinstance(value, float):

                normalized.append(
                    ["REAL", value.hex()]
                )

            elif isinstance(value, int):

                normalized.append(
                    ["INTEGER", str(value)]
                )

            elif value is None:

                normalized.append(
                    ["NULL", None]
                )

            else:

                normalized.append(
                    ["TEXT", str(value)]
                )

        digest.update(
            json.dumps(
                normalized,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        )

        digest.update(b"\n")

        rows += 1

    return {
        "Rows": rows,
        "Columns": len(columns),
        "Cells": rows * len(columns),
        "SHA256": digest.hexdigest().upper(),
    }


def validate_preservation(production, development):

    source_schema = schema_inventory(production)
    target_schema = schema_inventory(development)

    for key, sql in source_schema.items():

        control(
            f"Existing schema preserved: {key[0]} {key[1]}",
            sql,
            target_schema.get(key),
        )

    new_objects = set(target_schema) - set(source_schema)

    expected_objects = {
        ("view", name)
        for name in VIEWS
    }

    control(
        "Only registered inventory views added",
        sorted(expected_objects),
        sorted(new_objects),
    )

    tables = table_inventory(production)
    views = view_inventory(production)

    control(
        "Source and audit table count",
        85,
        len(tables),
    )

    control(
        "Existing enterprise view count",
        72,
        len(views),
    )

    for object_type, names in [
        ("table", tables),
        ("view", views),
    ]:

        for index, name in enumerate(names, start=1):

            print(
                f"  Preserving {object_type} "
                f"[{index}/{len(names)}]: {name}"
            )

            source = digest_query(
                production,
                name,
                object_type,
            )

            target = digest_query(
                development,
                name,
                object_type,
            )

            for field in [
                "Rows",
                "Columns",
                "Cells",
                "SHA256",
            ]:

                control(
                    f"{object_type} {name}: {field}",
                    source[field],
                    target[field],
                )

            PRESERVATION.append({
                "Object_Type": object_type,
                "Object_Name": name,
                "Source_Rows": source["Rows"],
                "Development_Rows": target["Rows"],
                "Source_Columns": source["Columns"],
                "Development_Columns": target["Columns"],
                "Source_Cells": source["Cells"],
                "Development_Cells": target["Cells"],
                "Source_SHA256": source["SHA256"],
                "Development_SHA256": target["SHA256"],
                "Status": (
                    "PASS"
                    if source == target
                    else "FAIL"
                ),
            })


# ============================================================
# 10. INVENTORY VIEW AND KEY VALIDATION
# ============================================================

def validate_inventory_views(connection):

    control(
        "Total development analytical views",
        97,
        len(view_inventory(connection)),
    )

    for name, definition in VIEWS.items():

        columns = [
            row[1]
            for row in connection.execute(
                f"PRAGMA table_info({quote(name)})"
            )
        ]

        rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(name)}",
        )

        keys = definition["Key"]

        key_sql = ", ".join(
            quote(key) for key in keys
        )

        null_sql = " OR ".join(
            f"{quote(key)} IS NULL"
            f" OR TRIM(CAST({quote(key)} AS TEXT)) = ''"
            for key in keys
        )

        null_rows = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {quote(name)}
            WHERE {null_sql}
            """,
        )

        unique_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {quote(name)}
                WHERE NOT ({null_sql})
                GROUP BY {key_sql}
            )
            """,
        )

        duplicates = rows - null_rows - unique_keys

        control(
            f"{name}: null analytical keys",
            0,
            null_rows,
        )

        control(
            f"{name}: duplicate analytical keys",
            0,
            duplicates,
        )

        control(
            f"{name}: key coverage",
            rows,
            unique_keys,
        )

        VIEW_INVENTORY.append({
            "View": name,
            "Purpose": definition["Purpose"],
            "Rows": rows,
            "Columns": len(columns),
            "Cells": rows * len(columns),
            "Analytical_Key": "|".join(keys),
            "Business_KPI_Approved": False,
        })

        KEY_RESULTS.append({
            "View": name,
            "Analytical_Key": "|".join(keys),
            "Rows": rows,
            "Null_Key_Rows": null_rows,
            "Unique_Keys": unique_keys,
            "Duplicate_Excess_Rows": duplicates,
            "Status": (
                "PASS"
                if null_rows == 0 and duplicates == 0
                else "FAIL"
            ),
        })

        print(
            f"  {name}: "
            f"{rows:,} rows; "
            f"{len(columns)} columns; "
            f"{duplicates:,} duplicate keys"
        )


# ============================================================
# 11. DEVELOPMENT BENCHMARKS
# ============================================================

def validate_benchmarks(connection):

    benchmarks = [

        ("Item master records", 266,
         "SELECT COUNT(*) FROM vw_inv_item"),

        ("Warehouse records", 2,
         "SELECT COUNT(*) FROM vw_inv_warehouse"),

        ("Inventory policy records", 478,
         "SELECT COUNT(*) FROM vw_inv_policy"),

        ("Candidate item-warehouse combinations", 532,
         "SELECT COUNT(*) FROM vw_inv_policy_coverage"),

        ("Active policy records", 475,
         """
         SELECT COUNT(*)
         FROM vw_inv_policy
         WHERE IsActive = 1
         """),

        ("Preserved missing list prices", 43,
         """
         SELECT COUNT(*)
         FROM vw_inv_item
         WHERE ListPriceMinor IS NULL
         """),

        ("Forecast detail records", 66496,
         "SELECT COUNT(*) FROM vw_inv_demand_forecast"),

        ("Current weekly forecast groups", 66496,
         "SELECT COUNT(*) FROM vw_inv_forecast_weekly"),

        ("Material requirement records", 53852,
         "SELECT COUNT(*) FROM vw_inv_material_requirement"),

        ("Supply recommendation records", 18732,
         "SELECT COUNT(*) FROM vw_inv_supply_recommendation"),

        ("Projected shortage assessment records", 18732,
         "SELECT COUNT(*) FROM vw_inv_projected_shortage"),

        ("Replenishment priority records", 18732,
         "SELECT COUNT(*) FROM vw_inv_replenishment_priority"),

        ("Conversion assessment records", 18732,
         "SELECT COUNT(*) FROM vw_inv_recommendation_conversion"),

        ("Recorded converted recommendations", 17583,
         """
         SELECT SUM(RecordedConvertedFlag)
         FROM vw_inv_supply_recommendation
         """),

        ("Recorded expedite recommendations", 11412,
         """
         SELECT SUM(ExpediteFlag)
         FROM vw_inv_supply_recommendation
         """),

        ("Goods receipt headers", 27683,
         "SELECT COUNT(*) FROM vw_inv_goods_receipt"),

        ("Purchase receipt lines", 29597,
         "SELECT COUNT(*) FROM vw_inv_goods_receipt_line"),

        ("Production receipt lines", 17352,
         "SELECT COUNT(*) FROM vw_inv_production_receipt"),

        ("Material issue lines", 70126,
         "SELECT COUNT(*) FROM vw_inv_material_issue"),

        ("Customer shipment lines", 27503,
         "SELECT COUNT(*) FROM vw_inv_shipment"),

        ("Customer return lines", 637,
         "SELECT COUNT(*) FROM vw_inv_sales_return"),

        ("Unified recorded movement lines", 145215,
         "SELECT COUNT(*) FROM vw_inv_recorded_movement"),

        ("Policy risk assessment records", 18732,
         "SELECT COUNT(*) FROM vw_inv_policy_risk"),

        ("Warehouse performance records", 2,
         "SELECT COUNT(*) FROM vw_inv_warehouse_performance"),

        ("Item performance records", 266,
         "SELECT COUNT(*) FROM vw_inv_item_performance"),

        ("Monthly movement line reconciliation", 145215,
         """
         SELECT SUM(RecordedMovementLines)
         FROM vw_inv_monthly_movement
         """),

        ("Item-warehouse movement line reconciliation", 145215,
         """
         SELECT SUM(RecordedMovementLines)
         FROM vw_inv_item_warehouse_movement
         """),

        ("Warehouse performance line reconciliation", 145215,
         """
         SELECT SUM(MovementLines)
         FROM vw_inv_warehouse_performance
         """),

        ("Item performance line reconciliation", 145215,
         """
         SELECT SUM(MovementLines)
         FROM vw_inv_item_performance
         """),

        ("Monthly performance line reconciliation", 145215,
         """
         SELECT SUM(MovementLines)
         FROM vw_inv_monthly_performance
         """),

        ("Planning recommendation reconciliation", 18732,
         """
         SELECT SUM(RecommendationRecords)
         FROM vw_inv_planning_performance
         """),

        ("Planning forecast reconciliation", 66496,
         """
         SELECT SUM(ForecastGroups)
         FROM vw_inv_planning_performance
         """),

        ("Returns incorrectly classified as inbound", 0,
         """
         SELECT COUNT(*)
         FROM vw_inv_recorded_movement
         WHERE MovementType = 'CUSTOMER_RETURN'
           AND ProposedInboundQuantity <> 0
         """),

        ("Nonphysical items included as eligible movements", 0,
         """
         SELECT COUNT(*)
         FROM vw_inv_recorded_movement
         WHERE PhysicalInventoryCandidateFlag = 0
           AND ProposedMovementEligibleFlag = 1
         """),

        ("Negative projected shortage magnitude", 0,
         """
         SELECT COUNT(*)
         FROM vw_inv_projected_shortage
         WHERE ProjectedShortageQuantity < 0
         """),
    ]

    for name, expected, sql in benchmarks:

        actual = scalar(connection, sql)

        passed = control(
            f"Benchmark: {name}",
            expected,
            actual,
        )

        BENCHMARKS.append({
            "Benchmark": name,
            "Expected": expected,
            "Actual": actual,
            "Status": "PASS" if passed else "FAIL",
        })

    # Additional diagnostics are not business approval gates.

    diagnostics = [

        (
            "Typed document matches",
            """
            SELECT SUM(TypedDocumentMatchFlag)
            FROM vw_inv_recommendation_conversion
            """,
        ),

        (
            "Reverse reference matches",
            """
            SELECT SUM(ReverseReferenceMatchFlag)
            FROM vw_inv_recommendation_conversion
            """,
        ),

        (
            "Technically linked conversions",
            """
            SELECT SUM(TechnicallyLinkedConversionFlag)
            FROM vw_inv_recommendation_conversion
            """,
        ),

        (
            "Converted recommendations without technical linkage",
            """
            SELECT COUNT(*)
            FROM vw_inv_recommendation_conversion
            WHERE RecordedConvertedFlag = 1
              AND TechnicallyLinkedConversionFlag = 0
            """,
        ),

        (
            "Recommendations without effective policy",
            """
            SELECT COUNT(*)
            FROM vw_inv_policy_risk
            WHERE EffectivePolicyMatchFlag = 0
            """,
        ),

        (
            "Proposed eligible movement lines",
            """
            SELECT SUM(ProposedMovementEligibleFlag)
            FROM vw_inv_recorded_movement
            """,
        ),
    ]

    for name, sql in diagnostics:

        BENCHMARKS.append({
            "Benchmark": name,
            "Expected": "DIAGNOSTIC",
            "Actual": scalar(connection, sql),
            "Status": "REVIEW",
        })


# ============================================================
# 12. GOVERNANCE RULES
# ============================================================

def register_governance():

    rules = [

        (
            "INV-G01",
            "Source preservation",
            "No source records or existing schema objects may change.",
        ),

        (
            "INV-G02",
            "Physical inventory",
            "Finished Good and Purchased Material are provisional "
            "physical inventory classifications.",
        ),

        (
            "INV-G03",
            "Inventory coverage",
            "Item-warehouse cross join is a candidate coverage universe, "
            "not a confirmed stocking assortment.",
        ),

        (
            "INV-G04",
            "Inventory balances",
            "Recorded movements do not establish actual stock on hand.",
        ),

        (
            "INV-G05",
            "Projected availability",
            "Projected balances are non-additive across planning records "
            "and must not be interpreted as physical balances.",
        ),

        (
            "INV-G06",
            "Material planning",
            "Retain source record IDs; do not deduplicate non-unique "
            "business-grain combinations.",
        ),

        (
            "INV-G07",
            "Forecast selection",
            "Use IsCurrent = 1 for current forecast summaries; "
            "approval dates are separate evidence.",
        ),

        (
            "INV-G08",
            "Recommendation conversion",
            "Match converted document type and identifier; "
            "evaluate reverse references independently.",
        ),

        (
            "INV-G09",
            "Returns",
            "Returns remain separate because sellable disposition "
            "and physical restocking are not confirmed.",
        ),

        (
            "INV-G10",
            "Quantity aggregation",
            "Do not aggregate quantities across different items "
            "or incompatible units of measure.",
        ),

        (
            "INV-G11",
            "Monetary precision",
            "Minor-unit conversions are provisional until "
            "independently checked using Decimal.",
        ),

        (
            "INV-G12",
            "Currency",
            "Currency is unconfirmed; no currency symbol or "
            "financial consolidation is authorized.",
        ),

        (
            "INV-G13",
            "Recorded standard cost",
            "Recorded movement costs are not inventory carrying values.",
        ),

        (
            "INV-G14",
            "Policy effective dates",
            "Policy risk uses inclusive effective dates at the "
            "planning bucket start; business approval remains pending.",
        ),

        (
            "INV-G15",
            "Movement eligibility",
            "Recorded status classifications are provisional "
            "and do not establish accounting posting eligibility.",
        ),

        (
            "INV-G16",
            "Ratios",
            "Recompute ratios from eligible numerator and denominator; "
            "do not average precomputed rates indiscriminately.",
        ),

        (
            "INV-G17",
            "Missing data",
            "Preserve missing numerical source values as NULL.",
        ),

        (
            "INV-G18",
            "Unsupported KPIs",
            "Actual stock, turnover, ageing, carrying value and "
            "physical inventory accuracy are not certified.",
        ),

        (
            "INV-G19",
            "Time aggregation",
            "Forecast and recommendation months use planning bucket "
            "start dates; movements use recorded event dates.",
        ),

        (
            "INV-G20",
            "Business certification",
            "Technical development does not approve business KPIs "
            "or authorize production promotion.",
        ),
    ]

    for rule_id, area, requirement in rules:

        GOVERNANCE.append({
            "Rule_ID": rule_id,
            "Area": area,
            "Requirement": requirement,
            "Business_Approved": False,
        })


# ============================================================
# 13. REPORT GENERATION
# ============================================================

def generate_reports():

    reports = {

        "695_inventory_development_evidence.csv":
            EVIDENCE,

        "696_inventory_analytical_view_inventory.csv":
            VIEW_INVENTORY,

        "697_inventory_source_preservation.csv":
            PRESERVATION,

        "698_inventory_analytical_key_validation.csv":
            KEY_RESULTS,

        "699_inventory_development_benchmarks.csv":
            BENCHMARKS,

        "700_inventory_governance_rules.csv":
            GOVERNANCE,

        "701_inventory_development_exceptions.csv":
            EXCEPTIONS,

        "702_inventory_development_controls.csv":
            CONTROLS,
    }

    hashes = {}

    sql_file = ARCHIVE / (
        "694_inventory_analytical_sql_definitions.sql"
    )

    if sql_file.exists():

        hashes[sql_file.name] = sha256_file(sql_file)

    for filename, records in reports.items():

        path = ARCHIVE / filename

        write_csv(path, records)

        hashes[filename] = sha256_file(path)

    return hashes


def publish_reports():

    files = sorted(
        path
        for path in ARCHIVE.iterdir()
        if path.suffix.lower() in (
            ".csv",
            ".json",
            ".sql",
        )
    )

    destinations = [
        VALIDATION / f"{RUN_ID}_{path.name}"
        for path in files
    ]

    for destination in destinations:

        if destination.exists():

            raise FileExistsError(destination)

    created = []

    try:

        for source, destination in zip(
            files,
            destinations,
        ):

            with destination.open("xb") as file:

                created.append(destination)
                file.write(source.read_bytes())

            if sha256_file(source) != sha256_file(destination):

                raise RuntimeError(
                    f"Report publication mismatch: {destination}"
                )

    except Exception:

        for destination in created:

            destination.unlink(missing_ok=True)

        raise


# ============================================================
# 14. MAIN EXECUTION
# ============================================================

def main():

    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    DEV_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    VALIDATION.mkdir(
        parents=True,
        exist_ok=True,
    )

    before = {}
    after = {}

    production = None
    development = None

    error = None

    candidate_hash = None

    target_created = False

    print("=" * 75)
    print("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    print("SCRIPT 37B - INVENTORY ANALYTICAL SQL DEVELOPMENT")
    print("=" * 75)

    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")
    print(f"Previous run: {PREVIOUS_RUN}")
    print(f"Development target: {TARGET}")
    print(f"Archive: {ARCHIVE}")

    try:

        # ----------------------------------------------------
        # STAGE 1
        # ----------------------------------------------------

        print("\n[1/12] Database continuity")

        before = database_hashes()

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: baseline SHA256",
                expected,
                before[name],
                fatal=True,
            )

        for path in DATABASES.values():

            check_sidecars(path)

        control(
            "Inventory development target does not exist",
            False,
            TARGET.exists(),
            fatal=True,
        )

        check_sidecars(TARGET)

        # ----------------------------------------------------
        # STAGE 2
        # ----------------------------------------------------

        print("\n[2/12] Historical evidence verification")

        verify_evidence()

        # ----------------------------------------------------
        # STAGE 3
        # ----------------------------------------------------

        print("\n[3/12] Production integrity and baseline")

        production = connect_read_only(PRODUCTION)

        control(
            "Production database integrity",
            "ok",
            scalar(production, "PRAGMA integrity_check"),
            fatal=True,
        )

        control(
            "Production query-only protection",
            1,
            scalar(production, "PRAGMA query_only"),
            fatal=True,
        )

        control(
            "Production tables",
            85,
            len(table_inventory(production)),
            fatal=True,
        )

        control(
            "Production views",
            72,
            len(view_inventory(production)),
            fatal=True,
        )

        # ----------------------------------------------------
        # STAGE 4
        # ----------------------------------------------------

        print("\n[4/12] Verified development database copy")

        shutil.copy2(PRODUCTION, CANDIDATE)

        control(
            "Candidate initial database hash",
            before["Production"],
            sha256_file(CANDIDATE),
            fatal=True,
        )

        development = sqlite3.connect(CANDIDATE)

        development.execute(
            "PRAGMA journal_mode = DELETE"
        )

        # ----------------------------------------------------
        # STAGE 5
        # ----------------------------------------------------

        print("\n[5/12] Inventory SQL registry")

        build_registry()

        export_sql_definitions()

        # ----------------------------------------------------
        # STAGE 6
        # ----------------------------------------------------

        print("\n[6/12] Create 25 analytical SQL views")

        create_views(development)

        development.execute(
            "PRAGMA query_only = ON"
        )

        # ----------------------------------------------------
        # STAGE 7
        # ----------------------------------------------------

        print("\n[7/12] Development integrity")

        control(
            "Development database integrity",
            "ok",
            scalar(development, "PRAGMA integrity_check"),
            fatal=True,
        )

        control(
            "Development tables unchanged in count",
            85,
            len(table_inventory(development)),
        )

        # ----------------------------------------------------
        # STAGE 8
        # ----------------------------------------------------

        print("\n[8/12] Source and existing view preservation")

        validate_preservation(
            production,
            development,
        )

        # ----------------------------------------------------
        # STAGE 9
        # ----------------------------------------------------

        print("\n[9/12] Inventory analytical key validation")

        validate_inventory_views(development)

        # ----------------------------------------------------
        # STAGE 10
        # ----------------------------------------------------

        print("\n[10/12] Development benchmark validation")

        validate_benchmarks(development)

        # ----------------------------------------------------
        # STAGE 11
        # ----------------------------------------------------

        print("\n[11/12] Governance and development gates")

        register_governance()

        control(
            "All inventory views assessed",
            25,
            len(VIEW_INVENTORY),
        )

        control(
            "All original tables and views assessed",
            157,
            len(PRESERVATION),
        )

        control(
            "All original tables and views preserved",
            157,
            sum(
                row["Status"] == "PASS"
                for row in PRESERVATION
            ),
        )

        control(
            "All inventory analytical keys unique",
            25,
            sum(
                row["Status"] == "PASS"
                for row in KEY_RESULTS
            ),
        )

    except Exception as exc:

        error = f"{type(exc).__name__}: {exc}"

        traceback.print_exc()

    finally:

        if development is not None:

            development.close()

        if production is not None:

            production.close()

    # --------------------------------------------------------
    # STAGE 12
    # --------------------------------------------------------

    print("\n[12/12] Database preservation and publication")

    try:

        after = database_hashes()

        control(
            "All five protected databases unchanged",
            True,
            before == after and len(after) == 5,
        )

        for path in DATABASES.values():

            check_sidecars(path)

        if CANDIDATE.exists():

            check_sidecars(CANDIDATE)

            candidate_hash = sha256_file(CANDIDATE)

    except Exception as exc:

        message = f"{type(exc).__name__}: {exc}"

        error = (
            error + "; " + message
            if error else message
        )

    unchanged = (
        before == after
        and len(after) == 5
    )

    technical_passed = (
        error is None
        and unchanged
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
        and len(VIEW_INVENTORY) == 25
        and len(PRESERVATION) == 157
        and len(KEY_RESULTS) == 25
        and len(EVIDENCE) == 13
        and candidate_hash is not None
    )

    # Publish a new development database only after all gates.
    # Existing files are never overwritten.

    if technical_passed:

        try:

            with TARGET.open("xb") as destination:

                target_created = True

                with CANDIDATE.open("rb") as source:

                    shutil.copyfileobj(
                        source,
                        destination,
                        length=1024 * 1024,
                    )

            control(
                "Published development database hash",
                candidate_hash,
                sha256_file(TARGET),
                fatal=True,
            )

            control(
                "Protected databases unchanged after publication",
                before,
                database_hashes(),
                fatal=True,
            )

        except Exception as exc:

            error = f"Development publication error: {exc}"

            technical_passed = False

            if target_created:

                TARGET.unlink(missing_ok=True)
                target_created = False

    assessed = len(CONTROLS)

    passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    failed = assessed - passed

    preserved_tables = [
        row for row in PRESERVATION
        if row["Object_Type"] == "table"
        and row["Status"] == "PASS"
    ]

    preserved_views = [
        row for row in PRESERVATION
        if row["Object_Type"] == "view"
        and row["Status"] == "PASS"
    ]

    summary = {

        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,

        "Previous_Supplementary_Run_ID":
            PREVIOUS_RUN,

        "Previous_Summary_SHA256":
            PREVIOUS_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Protected_Databases_Assessed": 5,

        "Source_And_Audit_Tables_Preserved":
            len(preserved_tables),

        "Source_And_Audit_Rows_Preserved":
            sum(
                row["Source_Rows"]
                for row in preserved_tables
            ),

        "Existing_Enterprise_Views_Preserved":
            len(preserved_views),

        "Existing_Enterprise_View_Rows_Preserved":
            sum(
                row["Source_Rows"]
                for row in preserved_views
            ),

        "Existing_Enterprise_View_Cells_Preserved":
            sum(
                row["Source_Cells"]
                for row in preserved_views
            ),

        "Inventory_SQL_Views_Assessed":
            len(VIEW_INVENTORY),

        "Inventory_Analytical_Rows":
            sum(
                row["Rows"]
                for row in VIEW_INVENTORY
            ),

        "Inventory_Analytical_Columns":
            sum(
                row["Columns"]
                for row in VIEW_INVENTORY
            ),

        "Inventory_Analytical_Cells":
            sum(
                row["Cells"]
                for row in VIEW_INVENTORY
            ),

        "Inventory_Analytical_Keys_Validated":
            sum(
                row["Status"] == "PASS"
                for row in KEY_RESULTS
            ),

        "Duplicate_Analytical_Key_Rows":
            sum(
                row["Duplicate_Excess_Rows"]
                for row in KEY_RESULTS
            ),

        "Null_Analytical_Key_Rows":
            sum(
                row["Null_Key_Rows"]
                for row in KEY_RESULTS
            ),

        "Total_Development_Views": (
            97 if technical_passed else None
        ),

        "Benchmarks_Assessed":
            sum(
                row["Status"] in ("PASS", "FAIL")
                for row in BENCHMARKS
            ),

        "Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARKS
            ),

        "Benchmarks_Failed":
            sum(
                row["Status"] == "FAIL"
                for row in BENCHMARKS
            ),

        "Diagnostic_Indicators":
            sum(
                row["Status"] == "REVIEW"
                for row in BENCHMARKS
            ),

        "Governance_Rules":
            len(GOVERNANCE),

        "Controls_Assessed": assessed,
        "Controls_Passed": passed,
        "Controls_Failed": failed,

        "Database_SHA256_Before": before,
        "Database_SHA256_After": after,

        "All_Protected_Databases_Unchanged":
            unchanged,

        "Candidate_Database_SHA256":
            candidate_hash,

        "Development_Database_SHA256": (
            candidate_hash
            if technical_passed
            else None
        ),

        "Development_Database":
            str(TARGET),

        "Development_Database_Published":
            technical_passed and target_created,

        "Production_Database_Promoted": False,

        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,

        "Business_Relationships_Approved": 0,
        "Business_KPIs_Certified": 0,

        "Monetary_Precision_Certified": False,
        "Aggregation_Certified": False,
        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,
        "Inventory_Valuation_Approved": False,
        "Inventory_Turnover_Certified": False,
        "Inventory_Ageing_Certified": False,

        "Business_Approval_Completed": False,

        "Technical_Development_Passed":
            technical_passed,

        "Ready_For_Script_37C":
            technical_passed,

        "Ready_For_Production_Promotion": False,

        "Execution_Error": error,

        "Execution_Time_Seconds":
            round(time.perf_counter() - started, 2),

        "Run_Archive": str(ARCHIVE),
    }

    summary_path = (
        ARCHIVE
        / "703_inventory_development_summary.json"
    )

    try:

        summary["Report_SHA256"] = generate_reports()

        write_json(summary_path, summary)

        if technical_passed:

            publish_reports()

    except Exception as exc:

        technical_passed = False

        if target_created:

            TARGET.unlink(missing_ok=True)
            target_created = False

        summary["Technical_Development_Passed"] = False
        summary["Ready_For_Script_37C"] = False

        summary["Development_Database_Published"] = False

        summary["Development_Database_SHA256"] = None

        summary["Execution_Error"] = (
            f"Evidence publication error: {exc}"
        )

        write_json(summary_path, summary)

    print("\n" + "=" * 75)
    print("INVENTORY SQL DEVELOPMENT COMPLETION")
    print("=" * 75)

    print(
        json.dumps(
            summary,
            indent=2,
            default=str,
        )
    )

    print("\n" + "=" * 75)

    if technical_passed:

        print("SCRIPT 37B COMPLETED SUCCESSFULLY.")
        print("25 inventory analytical views developed.")
        print("97 total development analytical views.")
        print("All protected databases preserved.")
        print("Ready for Script 37C.")
        print("Production promotion remains prohibited.")

    else:

        print("SCRIPT 37B DID NOT PASS.")
        print("Review archived development evidence.")
        print("Do not proceed to Script 37C.")

    print(f"Archive: {ARCHIVE}")

    return 0 if technical_passed else 1


if __name__ == "__main__":

    raise SystemExit(main())
