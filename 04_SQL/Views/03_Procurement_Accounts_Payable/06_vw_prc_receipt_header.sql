CREATE VIEW "vw_prc_receipt_header" AS
SELECT
    r.GoodsReceiptID,
    r.ReceiptNumber,
    r.ReceiptDate,
    r.PurchaseOrderID,
    r.WarehouseID,
    r.ReceivedByEmployeeID,
    r.Status AS RecordedStatus,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,

    CASE
        WHEN r.ReceiptDate >= o.OrderDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CAST(strftime('%Y', r.ReceiptDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', r.ReceiptDate) AS INTEGER)
        AS CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceipt r

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = r.PurchaseOrderID;
