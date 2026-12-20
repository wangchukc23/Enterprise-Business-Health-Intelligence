CREATE VIEW "vw_prc_order_line" AS
SELECT
    l.POLineID,
    l.PurchaseOrderID,
    l.RequisitionID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    CAST(ROUND(CAST(l.UnitCost AS REAL) * 100, 0) AS INTEGER) AS UnitCostMinor,
    CAST(ROUND(CAST(l.LineTotal AS REAL) * 100, 0) AS INTEGER) AS LineTotalMinor,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,
    o.RecordedStatus,
    o.CalendarYear,
    o.CalendarMonth,
    o.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrderLine l

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = l.PurchaseOrderID;
