CREATE VIEW "vw_prc_invoice_line" AS
SELECT
    l.PILineID,
    l.PurchaseInvoiceID,
    l.POLineID,
    l.GoodsReceiptLineID,
    l.AccrualJournalEntryID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    CAST(ROUND(CAST(l.UnitCost AS REAL) * 100, 0) AS INTEGER) AS UnitCostMinor,
    CAST(ROUND(CAST(l.LineTotal AS REAL) * 100, 0) AS INTEGER) AS LineTotalMinor,

    i.SupplierID,
    i.PurchaseOrderID,
    i.InvoiceDate,
    i.DueDate,
    i.RecordedStatus,
    i.CalendarYear,
    i.CalendarMonth,
    i.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoiceLine l

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = l.PurchaseInvoiceID;
