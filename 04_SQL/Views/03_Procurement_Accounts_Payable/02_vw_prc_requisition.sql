CREATE VIEW "vw_prc_requisition" AS
SELECT
    RequisitionID,
    RequisitionNumber,
    RequestDate,
    RequestedByEmployeeID,
    CostCenterID,
    ItemID,
    Quantity,
    EstimatedUnitCost,

    CAST(ROUND(CAST(EstimatedUnitCost AS REAL) * 100, 0) AS INTEGER)
        AS EstimatedUnitCostMinor,

    ApprovedByEmployeeID,
    ApprovedDate,
    Status AS RecordedStatus,
    SupplyPlanRecommendationID,

    CASE
        WHEN ApprovedDate >= RequestDate
        THEN CAST(
            julianday(ApprovedDate)
            - julianday(RequestDate)
            AS INTEGER
        )
    END AS ApprovalDays,

    0 AS BusinessApproved
FROM PurchaseRequisition;
