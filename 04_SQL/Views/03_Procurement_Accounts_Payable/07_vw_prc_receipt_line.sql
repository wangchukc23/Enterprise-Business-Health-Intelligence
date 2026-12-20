CREATE VIEW "vw_prc_receipt_line" AS
SELECT
    l.GoodsReceiptLineID,
    l.GoodsReceiptID,
    l.POLineID,
    l.LineNumber,
    l.ItemID,
    l.QuantityReceived,
    l.ExtendedStandardCost,

    CAST(ROUND(CAST(l.ExtendedStandardCost AS REAL) * 100, 0) AS INTEGER)
        AS ExtendedStandardCostMinor,

    h.ReceiptDate,
    h.PurchaseOrderID,
    h.WarehouseID,
    h.SupplierID,
    h.OrderDate,
    h.ExpectedDeliveryDate,
    h.RecordedStatus,
    h.ChronologyMatch,
    h.CalendarYear,
    h.CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceiptLine l

LEFT JOIN vw_prc_receipt_header h
    ON h.GoodsReceiptID = l.GoodsReceiptID;
