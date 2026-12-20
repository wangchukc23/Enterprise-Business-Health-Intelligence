CREATE VIEW "vw_prc_monthly_payment_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PaymentCount,

    SUM(AmountMinor)
        AS RecordedPaymentValueMinor,

    SUM(
        CASE
            WHEN EligibleForDiagnosticAllocation = 1
            THEN AmountMinor
            ELSE 0
        END
    ) AS EligiblePaymentValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_disbursement_payment

GROUP BY
    CalendarYear,
    CalendarMonth;
