CREATE VIEW "vw_prc_supplier_performance" AS
WITH orders AS (
    SELECT
        SupplierID,
        COUNT(*) AS PurchaseOrderCount,
        SUM(OrderTotalMinor)
            AS RecordedCommitmentsMinor

    FROM vw_prc_order_header

    GROUP BY SupplierID
),
delivery AS (
    SELECT
        SupplierID,

        SUM(AllLinesCompleted)
            AS CompletedOrders,

        SUM(
            CASE WHEN OnTimeDelivery = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeCompletedOrders

    FROM vw_prc_delivery_performance

    GROUP BY SupplierID
),
invoices AS (
    SELECT
        SupplierID,
        COUNT(*) AS InvoiceCount,

        SUM(GrandTotalMinor)
            AS RecordedInvoiceValueMinor

    FROM vw_prc_invoice_header

    GROUP BY SupplierID
),
balances AS (
    SELECT
        SupplierID,

        SUM(OutstandingBalanceMinor)
            AS OutstandingBalanceMinor,

        SUM(ExcessPaymentMinor)
            AS ExcessPaymentMinor,

        SUM(
            CASE WHEN SettlementDate IS NOT NULL
            THEN 1 ELSE 0 END
        ) AS SettledInvoices,

        SUM(
            CASE WHEN OnTimeSettlement = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeSettledInvoices

    FROM vw_prc_invoice_balance

    GROUP BY SupplierID
),
payments AS (
    SELECT
        SupplierID,
        COUNT(*) AS PaymentCount,

        SUM(AmountMinor)
            AS RecordedPaymentValueMinor

    FROM vw_prc_disbursement_payment

    GROUP BY SupplierID
)
SELECT
    s.SupplierID,
    s.SupplierName,
    s.SupplierCategory,
    s.SupplierRiskRating,
    s.IsApproved,
    s.DefaultCurrency,
    s.PaymentTerms,

    COALESCE(o.PurchaseOrderCount, 0)
        AS PurchaseOrderCount,

    COALESCE(o.RecordedCommitmentsMinor, 0)
        AS RecordedCommitmentsMinor,

    100.0 *
        COALESCE(o.RecordedCommitmentsMinor, 0)
        / NULLIF(
            (
                SELECT SUM(RecordedCommitmentsMinor)
                FROM orders
            ),
            0
        ) AS CommitmentSharePct,

    COALESCE(d.CompletedOrders, 0)
        AS CompletedOrders,

    COALESCE(d.OnTimeCompletedOrders, 0)
        AS OnTimeCompletedOrders,

    100.0 *
        d.OnTimeCompletedOrders
        / NULLIF(d.CompletedOrders, 0)
        AS DiagnosticOnTimeDeliveryPct,

    COALESCE(i.InvoiceCount, 0)
        AS InvoiceCount,

    COALESCE(i.RecordedInvoiceValueMinor, 0)
        AS RecordedInvoiceValueMinor,

    COALESCE(p.PaymentCount, 0)
        AS PaymentCount,

    COALESCE(p.RecordedPaymentValueMinor, 0)
        AS RecordedPaymentValueMinor,

    COALESCE(b.OutstandingBalanceMinor, 0)
        AS OutstandingBalanceMinor,

    COALESCE(b.ExcessPaymentMinor, 0)
        AS ExcessPaymentMinor,

    COALESCE(b.SettledInvoices, 0)
        AS SettledInvoices,

    COALESCE(b.OnTimeSettledInvoices, 0)
        AS OnTimeSettledInvoices,

    100.0 *
        b.OnTimeSettledInvoices
        / NULLIF(b.SettledInvoices, 0)
        AS DiagnosticOnTimeSettlementPct,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_supplier s

LEFT JOIN orders o
    ON o.SupplierID = s.SupplierID

LEFT JOIN delivery d
    ON d.SupplierID = s.SupplierID

LEFT JOIN invoices i
    ON i.SupplierID = s.SupplierID

LEFT JOIN balances b
    ON b.SupplierID = s.SupplierID

LEFT JOIN payments p
    ON p.SupplierID = s.SupplierID;
