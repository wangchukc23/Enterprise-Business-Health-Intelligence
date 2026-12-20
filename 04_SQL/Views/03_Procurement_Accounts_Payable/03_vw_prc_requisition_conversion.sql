CREATE VIEW "vw_prc_requisition_conversion" AS
WITH linked_orders AS (
    SELECT
        l.RequisitionID,
        COUNT(*) AS LinkedOrderLines,
        COUNT(DISTINCT l.PurchaseOrderID)
            AS LinkedOrders,
        MIN(o.OrderDate) AS FirstOrderDate
    FROM PurchaseOrderLine l
    JOIN PurchaseOrder o
        ON o.PurchaseOrderID = l.PurchaseOrderID
    GROUP BY l.RequisitionID
)
SELECT
    r.*,

    COALESCE(l.LinkedOrderLines, 0)
        AS LinkedOrderLines,

    COALESCE(l.LinkedOrders, 0)
        AS LinkedOrders,

    l.FirstOrderDate,

    CASE
        WHEN l.FirstOrderDate >= r.RequestDate
        THEN CAST(
            julianday(l.FirstOrderDate)
            - julianday(r.RequestDate)
            AS INTEGER
        )
    END AS ConversionDays,

    CASE
        WHEN l.FirstOrderDate < r.RequestDate
        THEN 1 ELSE 0
    END AS NegativeConversionCycle,

    CASE
        WHEN COALESCE(l.LinkedOrders, 0) > 0
        THEN 1 ELSE 0
    END AS ConvertedFlag

FROM vw_prc_requisition r

LEFT JOIN linked_orders l
    ON l.RequisitionID = r.RequisitionID;
