CREATE VIEW "vw_prc_monthly_invoice_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS InvoiceCount,

    SUM(SubTotalMinor) AS SubTotalMinor,
    SUM(TaxAmountMinor) AS TaxAmountMinor,
    SUM(GrandTotalMinor) AS GrandTotalMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_header

GROUP BY
    CalendarYear,
    CalendarMonth;
