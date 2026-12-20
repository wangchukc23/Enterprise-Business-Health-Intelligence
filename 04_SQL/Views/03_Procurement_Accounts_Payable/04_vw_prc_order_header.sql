CREATE VIEW "vw_prc_order_header" AS
SELECT
    o.PurchaseOrderID,
    o.PONumber,
    o.OrderDate,
    o.SupplierID,
    o.RequisitionID,
    o.ExpectedDeliveryDate,
    o.Status AS RecordedStatus,
    o.CreatedByEmployeeID,
    o.ApprovedByEmployeeID,
    o.OrderTotal,

    CAST(ROUND(CAST(o.OrderTotal AS REAL) * 100, 0) AS INTEGER)
        AS OrderTotalMinor,

    s.SupplierCategory,
    s.SupplierRiskRating,
    s.DefaultCurrency,

    CAST(strftime('%Y', o.OrderDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', o.OrderDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrder o

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = o.SupplierID;
