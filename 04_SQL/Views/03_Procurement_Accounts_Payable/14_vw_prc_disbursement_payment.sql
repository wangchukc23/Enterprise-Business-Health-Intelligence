CREATE VIEW "vw_prc_disbursement_payment" AS
SELECT
    p.DisbursementID,
    p.PaymentNumber,
    p.PaymentDate,
    p.SupplierID,
    p.PurchaseInvoiceID,
    p.Amount,

    CAST(ROUND(CAST(p.Amount AS REAL) * 100, 0) AS INTEGER) AS AmountMinor,

    p.PaymentMethod,
    p.ApprovedByEmployeeID,
    p.ClearedDate,

    i.InvoiceDate,
    i.DueDate,
    i.GrandTotalMinor AS InvoiceAmountMinor,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
        THEN 1 ELSE 0
    END AS InvoiceFound,

    CASE
        WHEN p.SupplierID = i.SupplierID
        THEN 1 ELSE 0
    END AS SupplierMatch,

    CASE
        WHEN p.PaymentDate >= i.InvoiceDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
         AND p.SupplierID = i.SupplierID
         AND p.PaymentDate >= i.InvoiceDate
         AND p.PaymentDate <= '2027-02-23'
        THEN 1 ELSE 0
    END AS EligibleForDiagnosticAllocation,

    '2027-02-23' AS ReportingCutoff,

    CAST(strftime('%Y', p.PaymentDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', p.PaymentDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM DisbursementPayment p

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = p.PurchaseInvoiceID;
