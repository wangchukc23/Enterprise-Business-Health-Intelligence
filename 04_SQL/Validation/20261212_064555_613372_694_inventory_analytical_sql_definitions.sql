-- INVENTORY AND WAREHOUSE ANALYTICAL VIEWS
-- Run ID: 20261212_064555_613372
-- Development SQL only

-- Item master and proposed physical inventory classification
CREATE VIEW "vw_inv_item" AS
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

        FROM Item;

-- Warehouse master
CREATE VIEW "vw_inv_warehouse" AS
SELECT
            WarehouseID,
            WarehouseName,
            Address,
            City,
            State,
            ManagerID
        FROM Warehouse;

-- Inventory policy thresholds and effective dates
CREATE VIEW "vw_inv_policy" AS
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
            ON p.ItemID = i.ItemID;

-- Policy coverage across candidate item-warehouse combinations
CREATE VIEW "vw_inv_policy_coverage" AS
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
           AND w.WarehouseID = p.WarehouseID;

-- Forecast detail with current and recorded approval indicators
CREATE VIEW "vw_inv_demand_forecast" AS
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
            ON f.ItemID = i.ItemID;

-- Current weekly forecast at item-warehouse-week grain
CREATE VIEW "vw_inv_forecast_weekly" AS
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
            UnitOfMeasure;

-- Material requirement detail; projected balances are non-additive
CREATE VIEW "vw_inv_material_requirement" AS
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
            ON m.ComponentItemID = i.ItemID;

-- Supply planning recommendations at original record grain
CREATE VIEW "vw_inv_supply_recommendation" AS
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
            ON s.ItemID = i.ItemID;

-- Projected shortage exposure, not observed physical stockouts
CREATE VIEW "vw_inv_projected_shortage" AS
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

        FROM vw_inv_supply_recommendation;

-- Recorded replenishment priority and planned release timing
CREATE VIEW "vw_inv_replenishment_priority" AS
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

        FROM vw_inv_supply_recommendation;

-- Typed document conversion and reverse-reference validation
CREATE VIEW "vw_inv_recommendation_conversion" AS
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
               wl.SupplyPlanRecommendationID;

-- Purchase receipt headers and proposed movement eligibility
CREATE VIEW "vw_inv_goods_receipt" AS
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

        FROM GoodsReceipt;

-- Recorded purchase_receipt line detail
CREATE VIEW "vw_inv_goods_receipt_line" AS
SELECT
            l.GoodsReceiptLineID AS SourceLineID,
            h.GoodsReceiptID AS SourceHeaderID,

            'PURCHASE_RECEIPT' AS MovementType,
            'INBOUND' AS MovementDirection,

            h.ReceiptDate AS MovementDate,

            SUBSTR(h.ReceiptDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityReceived AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Received', 'Partially Received')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.GoodsReceiptID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityReceived IS NOT NULL
                 AND julianday(h.ReceiptDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'PURCHASE_RECEIPT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM GoodsReceiptLine AS l

        LEFT JOIN GoodsReceipt AS h
            ON l.GoodsReceiptID = h.GoodsReceiptID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- Recorded production_receipt line detail
CREATE VIEW "vw_inv_production_receipt" AS
SELECT
            l.ProductionCompletionLineID AS SourceLineID,
            h.ProductionCompletionID AS SourceHeaderID,

            'PRODUCTION_RECEIPT' AS MovementType,
            'INBOUND' AS MovementDirection,

            h.CompletionDate AS MovementDate,

            SUBSTR(h.CompletionDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityCompleted AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardTotalCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Completed')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.ProductionCompletionID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityCompleted IS NOT NULL
                 AND julianday(h.CompletionDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'PRODUCTION_RECEIPT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM ProductionCompletionLine AS l

        LEFT JOIN ProductionCompletion AS h
            ON l.ProductionCompletionID = h.ProductionCompletionID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- Recorded material_issue line detail
CREATE VIEW "vw_inv_material_issue" AS
SELECT
            l.MaterialIssueLineID AS SourceLineID,
            h.MaterialIssueID AS SourceHeaderID,

            'MATERIAL_ISSUE' AS MovementType,
            'OUTBOUND' AS MovementDirection,

            h.IssueDate AS MovementDate,

            SUBSTR(h.IssueDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityIssued AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Issued')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.MaterialIssueID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityIssued IS NOT NULL
                 AND julianday(h.IssueDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'MATERIAL_ISSUE' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM MaterialIssueLine AS l

        LEFT JOIN MaterialIssue AS h
            ON l.MaterialIssueID = h.MaterialIssueID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- Recorded customer_shipment line detail
CREATE VIEW "vw_inv_shipment" AS
SELECT
            l.ShipmentLineID AS SourceLineID,
            h.ShipmentID AS SourceHeaderID,

            'CUSTOMER_SHIPMENT' AS MovementType,
            'OUTBOUND' AS MovementDirection,

            h.ShipmentDate AS MovementDate,

            SUBSTR(h.ShipmentDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityShipped AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Delivered', 'In Transit')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.ShipmentID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityShipped IS NOT NULL
                 AND julianday(h.ShipmentDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'CUSTOMER_SHIPMENT' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM ShipmentLine AS l

        LEFT JOIN Shipment AS h
            ON l.ShipmentID = h.ShipmentID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- Recorded customer_return line detail
CREATE VIEW "vw_inv_sales_return" AS
SELECT
            l.SalesReturnLineID AS SourceLineID,
            h.SalesReturnID AS SourceHeaderID,

            'CUSTOMER_RETURN' AS MovementType,
            'RETURN_UNCONFIRMED' AS MovementDirection,

            h.ReturnDate AS MovementDate,

            SUBSTR(h.ReturnDate, 1, 7)
                AS MovementMonth,

            h.WarehouseID,
            l.ItemID,
            i.ItemType,
            i.UnitOfMeasure,
            i.PhysicalInventoryCandidateFlag,
            h.Status AS SourceStatus,

            CAST(l.QuantityReturned AS REAL)
                AS RecordedQuantity,

            CAST(
                ROUND(
                    CAST(l.ExtendedStandardCost AS REAL) * 100
                )
                AS INTEGER
            ) AS RecordedStandardCostMinor,

            CASE
                WHEN h.Status IN ('Credited', 'Refunded')
                 AND i.PhysicalInventoryCandidateFlag = 1
                 AND h.SalesReturnID IS NOT NULL
                 AND w.WarehouseID IS NOT NULL
                 AND i.ItemID IS NOT NULL
                 AND i.UnitOfMeasure IS NOT NULL
                 AND l.QuantityReturned IS NOT NULL
                 AND julianday(h.ReturnDate) IS NOT NULL

                THEN 1 ELSE 0
            END AS ProposedMovementEligibleFlag,

            CASE
                WHEN 'CUSTOMER_RETURN' = 'CUSTOMER_RETURN'
                THEN 1 ELSE 0
            END AS ReturnDispositionUnconfirmedFlag

        FROM SalesReturnLine AS l

        LEFT JOIN SalesReturn AS h
            ON l.SalesReturnID = h.SalesReturnID

        LEFT JOIN vw_inv_item AS i
            ON l.ItemID = i.ItemID

        LEFT JOIN vw_inv_warehouse AS w
            ON h.WarehouseID = w.WarehouseID;

-- Unified recorded events; not a complete inventory ledger
CREATE VIEW "vw_inv_recorded_movement" AS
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
            SELECT * FROM vw_inv_goods_receipt_line
UNION ALL
SELECT * FROM vw_inv_production_receipt
UNION ALL
SELECT * FROM vw_inv_material_issue
UNION ALL
SELECT * FROM vw_inv_shipment
UNION ALL
SELECT * FROM vw_inv_sales_return
        ) AS movement;

-- Monthly movement totals by item, warehouse, unit and type
CREATE VIEW "vw_inv_monthly_movement" AS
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
            MovementType;

-- Recorded item-warehouse flows; not ending inventory
CREATE VIEW "vw_inv_item_warehouse_movement" AS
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
            UnitOfMeasure;

-- Projected availability compared with date-effective policy
CREATE VIEW "vw_inv_policy_risk" AS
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
           );

-- Preaggregated weekly planning activity without fan-out
CREATE VIEW "vw_inv_planning_performance" AS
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
            ON k.ItemID = i.ItemID;

-- Warehouse activity and proposed policy coverage
CREATE VIEW "vw_inv_warehouse_performance" AS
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
            ON w.WarehouseID = p.WarehouseID;

-- Item-level planning and recorded movement performance
CREATE VIEW "vw_inv_item_performance" AS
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
            ON i.ItemID = p.ItemID;

-- Monthly operational and planning record-count indicators
CREATE VIEW "vw_inv_monthly_performance" AS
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
            ON k.ReportingMonth = p.ReportingMonth;

