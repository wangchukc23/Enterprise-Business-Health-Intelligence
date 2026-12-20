CREATE VIEW "vw_prc_payables_ageing" AS
SELECT
    ReportingCutoff,
    AgeingBucket,
    COUNT(*) AS InvoiceCount,

    SUM(InvoiceAmountMinor)
        AS InvoiceAmountMinor,

    SUM(AllocatedPaymentMinor)
        AS AllocatedPaymentMinor,

    SUM(OutstandingBalanceMinor)
        AS OutstandingBalanceMinor,

    SUM(ExcessPaymentMinor)
        AS ExcessPaymentMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_balance

GROUP BY
    ReportingCutoff,
    AgeingBucket;
