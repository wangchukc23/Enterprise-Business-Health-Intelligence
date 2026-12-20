CREATE VIEW "vw_prc_invoice_balance" AS
WITH eligible_payments AS (
    SELECT
        PurchaseInvoiceID,
        DisbursementID,
        PaymentDate,
        AmountMinor,
        InvoiceAmountMinor,

        SUM(AmountMinor) OVER (
            PARTITION BY PurchaseInvoiceID
            ORDER BY PaymentDate, DisbursementID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativePaymentMinor

    FROM vw_prc_disbursement_payment

    WHERE EligibleForDiagnosticAllocation = 1
),
allocated AS (
    SELECT
        PurchaseInvoiceID,

        COUNT(*) AS EligiblePaymentCount,

        SUM(AmountMinor)
            AS AllocatedPaymentMinor,

        MIN(
            CASE
                WHEN CumulativePaymentMinor >=
                     InvoiceAmountMinor
                THEN PaymentDate
            END
        ) AS SettlementDate

    FROM eligible_payments

    GROUP BY PurchaseInvoiceID
),
base AS (
    SELECT
        i.PurchaseInvoiceID,
        i.SupplierID,
        i.InvoiceDate,
        i.DueDate,
        i.RecordedStatus,

        i.GrandTotalMinor AS InvoiceAmountMinor,

        COALESCE(a.EligiblePaymentCount, 0)
            AS EligiblePaymentCount,

        COALESCE(a.AllocatedPaymentMinor, 0)
            AS AllocatedPaymentMinor,

        i.GrandTotalMinor -
            COALESCE(a.AllocatedPaymentMinor, 0)
            AS SignedBalanceMinor,

        a.SettlementDate,

        '2027-02-23' AS ReportingCutoff

    FROM vw_prc_invoice_header i

    LEFT JOIN allocated a
        ON a.PurchaseInvoiceID = i.PurchaseInvoiceID
),
balances AS (
    SELECT
        *,

        MAX(SignedBalanceMinor, 0)
            AS OutstandingBalanceMinor,

        MAX(-SignedBalanceMinor, 0)
            AS ExcessPaymentMinor,

        CASE
            WHEN SignedBalanceMinor > 0
            THEN MAX(
                CAST(
                    julianday(ReportingCutoff)
                    - julianday(DueDate)
                    AS INTEGER
                ),
                0
            )
            ELSE 0
        END AS OverdueDays

    FROM base
)
SELECT
    *,

    CASE
        WHEN OutstandingBalanceMinor = 0
            THEN 'Settled'

        WHEN DueDate IS NULL
            THEN 'Unknown due date'

        WHEN OverdueDays = 0
            THEN 'Not overdue'

        WHEN OverdueDays <= 30
            THEN '1-30'

        WHEN OverdueDays <= 60
            THEN '31-60'

        WHEN OverdueDays <= 90
            THEN '61-90'

        ELSE 'Over 90'

    END AS AgeingBucket,

    CASE
        WHEN SignedBalanceMinor < 0
            THEN 'Overpaid'

        WHEN SignedBalanceMinor = 0
            THEN 'Paid'

        WHEN AllocatedPaymentMinor > 0
            THEN 'Partially Paid'

        ELSE 'Unpaid'

    END AS CalculatedStatus,

    CASE
        WHEN SettlementDate IS NULL THEN NULL
        WHEN SettlementDate <= DueDate THEN 1
        ELSE 0
    END AS OnTimeSettlement,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM balances;
