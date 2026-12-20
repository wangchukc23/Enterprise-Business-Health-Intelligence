CREATE VIEW "vw_prc_invoice_header" AS
SELECT
    i.PurchaseInvoiceID,
    i.InvoiceNumber,
    i.InvoiceDate,
    i.ReceivedDate,
    i.DueDate,
    i.PurchaseOrderID,
    i.SupplierID,
    i.SubTotal,
    i.TaxAmount,
    i.GrandTotal,

    CAST(ROUND(CAST(i.SubTotal AS REAL) * 100, 0) AS INTEGER) AS SubTotalMinor,
    CAST(ROUND(CAST(i.TaxAmount AS REAL) * 100, 0) AS INTEGER) AS TaxAmountMinor,
    CAST(ROUND(CAST(i.GrandTotal AS REAL) * 100, 0) AS INTEGER) AS GrandTotalMinor,

    i.Status AS RecordedStatus,
    i.ApprovedByEmployeeID,
    i.ApprovedDate,

    s.DefaultCurrency,

    CAST(strftime('%Y', i.InvoiceDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', i.InvoiceDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoice i

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = i.SupplierID;
