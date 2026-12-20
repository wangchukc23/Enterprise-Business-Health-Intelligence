BEGIN TRANSACTION;

CREATE VIEW "vw_prc_supplier" AS
SELECT
    SupplierID,
    SupplierName,
    City,
    State,
    Country,
    PaymentTerms,
    IsApproved,
    SupplierCategory,
    SupplierRiskRating,
    DefaultCurrency,
    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved
FROM Supplier;


CREATE VIEW "vw_prc_requisition" AS
SELECT
    RequisitionID,
    RequisitionNumber,
    RequestDate,
    RequestedByEmployeeID,
    CostCenterID,
    ItemID,
    Quantity,
    EstimatedUnitCost,

    CAST(ROUND(CAST(EstimatedUnitCost AS REAL) * 100, 0) AS INTEGER)
        AS EstimatedUnitCostMinor,

    ApprovedByEmployeeID,
    ApprovedDate,
    Status AS RecordedStatus,
    SupplyPlanRecommendationID,

    CASE
        WHEN ApprovedDate >= RequestDate
        THEN CAST(
            julianday(ApprovedDate)
            - julianday(RequestDate)
            AS INTEGER
        )
    END AS ApprovalDays,

    0 AS BusinessApproved
FROM PurchaseRequisition;


CREATE VIEW "vw_prc_requisition_conversion" AS
WITH linked_orders AS (
    SELECT
        l.RequisitionID,
        COUNT(*) AS LinkedOrderLines,
        COUNT(DISTINCT l.PurchaseOrderID)
            AS LinkedOrders,
        MIN(o.OrderDate) AS FirstOrderDate
    FROM PurchaseOrderLine l
    JOIN PurchaseOrder o
        ON o.PurchaseOrderID = l.PurchaseOrderID
    GROUP BY l.RequisitionID
)
SELECT
    r.*,

    COALESCE(l.LinkedOrderLines, 0)
        AS LinkedOrderLines,

    COALESCE(l.LinkedOrders, 0)
        AS LinkedOrders,

    l.FirstOrderDate,

    CASE
        WHEN l.FirstOrderDate >= r.RequestDate
        THEN CAST(
            julianday(l.FirstOrderDate)
            - julianday(r.RequestDate)
            AS INTEGER
        )
    END AS ConversionDays,

    CASE
        WHEN l.FirstOrderDate < r.RequestDate
        THEN 1 ELSE 0
    END AS NegativeConversionCycle,

    CASE
        WHEN COALESCE(l.LinkedOrders, 0) > 0
        THEN 1 ELSE 0
    END AS ConvertedFlag

FROM vw_prc_requisition r

LEFT JOIN linked_orders l
    ON l.RequisitionID = r.RequisitionID;


CREATE VIEW "vw_prc_order_header" AS
SELECT
    o.PurchaseOrderID,
    o.PONumber,
    o.OrderDate,
    o.SupplierID,
    o.RequisitionID,
    o.ExpectedDeliveryDate,
    o.Status AS RecordedStatus,
    o.CreatedByEmployeeID,
    o.ApprovedByEmployeeID,
    o.OrderTotal,

    CAST(ROUND(CAST(o.OrderTotal AS REAL) * 100, 0) AS INTEGER)
        AS OrderTotalMinor,

    s.SupplierCategory,
    s.SupplierRiskRating,
    s.DefaultCurrency,

    CAST(strftime('%Y', o.OrderDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', o.OrderDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrder o

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = o.SupplierID;


CREATE VIEW "vw_prc_order_line" AS
SELECT
    l.POLineID,
    l.PurchaseOrderID,
    l.RequisitionID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    CAST(ROUND(CAST(l.UnitCost AS REAL) * 100, 0) AS INTEGER) AS UnitCostMinor,
    CAST(ROUND(CAST(l.LineTotal AS REAL) * 100, 0) AS INTEGER) AS LineTotalMinor,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,
    o.RecordedStatus,
    o.CalendarYear,
    o.CalendarMonth,
    o.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrderLine l

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = l.PurchaseOrderID;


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


CREATE VIEW "vw_prc_order_fulfilment" AS
WITH receipt_checks AS (
    SELECT
        r.POLineID,
        r.GoodsReceiptLineID,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN r.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS ItemMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS OrderMatch,

        CASE
            WHEN r.ReceiptDate >= o.OrderDate
            THEN 1 ELSE 0
        END AS DateMatch

    FROM vw_prc_receipt_line r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID
),
receipt_profile AS (
    SELECT
        POLineID,
        COUNT(*) AS ReceiptLineCount,

        SUM(
            CASE WHEN ItemMatch = 0
            THEN 1 ELSE 0 END
        ) AS ItemConflicts,

        SUM(
            CASE WHEN OrderMatch = 0
            THEN 1 ELSE 0 END
        ) AS OrderConflicts,

        SUM(
            CASE WHEN DateMatch = 0
            THEN 1 ELSE 0 END
        ) AS DateConflicts

    FROM receipt_checks
    GROUP BY POLineID
),
eligible AS (
    SELECT
        POLineID,
        GoodsReceiptLineID,
        ReceiptDate,

        CAST(
            ROUND(
                CAST(QuantityReceived AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM receipt_checks

    WHERE ItemMatch = 1
      AND OrderMatch = 1
      AND DateMatch = 1
),
running_receipts AS (
    SELECT
        *,

        SUM(QuantityScaled) OVER (
            PARTITION BY POLineID
            ORDER BY ReceiptDate, GoodsReceiptLineID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativeQuantityScaled

    FROM eligible
),
aggregated AS (
    SELECT
        r.POLineID,

        COUNT(*) AS EligibleReceiptLines,

        SUM(r.QuantityScaled)
            AS ReceivedQuantityScaled,

        MIN(
            CASE
                WHEN r.CumulativeQuantityScaled >=
                    CAST(
                        ROUND(
                            CAST(o.Quantity AS REAL) * 100,
                            0
                        ) AS INTEGER
                    )
                THEN r.ReceiptDate
            END
        ) AS CompletionDate

    FROM running_receipts r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID

    GROUP BY r.POLineID
),
base AS (
    SELECT
        o.POLineID,
        o.PurchaseOrderID,
        o.SupplierID,
        o.ItemID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.Quantity AS OrderedQuantity,

        CAST(
            ROUND(
                CAST(o.Quantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS OrderedQuantityScaled,

        COALESCE(a.ReceivedQuantityScaled, 0)
            AS ReceivedQuantityScaled,

        COALESCE(a.EligibleReceiptLines, 0)
            AS EligibleReceiptLines,

        COALESCE(p.ReceiptLineCount, 0)
            AS ReceiptLineCount,

        COALESCE(p.ItemConflicts, 0)
            AS ItemConflicts,

        COALESCE(p.OrderConflicts, 0)
            AS OrderConflicts,

        COALESCE(p.DateConflicts, 0)
            AS DateConflicts,

        a.CompletionDate

    FROM vw_prc_order_line o

    LEFT JOIN aggregated a
        ON a.POLineID = o.POLineID

    LEFT JOIN receipt_profile p
        ON p.POLineID = o.POLineID
)
SELECT
    *,

    ReceivedQuantityScaled / 100.0
        AS EligibleReceivedQuantity,

    CASE
        WHEN EligibleReceiptLines = 0
            THEN 'No observed eligible receipt'

        WHEN ReceivedQuantityScaled <
             OrderedQuantityScaled
            THEN 'Partially received'

        WHEN ReceivedQuantityScaled =
             OrderedQuantityScaled
            THEN 'Fully received'

        ELSE 'Overreceived'

    END AS FulfilmentClassification,

    CASE
        WHEN CompletionDate IS NULL THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeCompletion,

    0 AS BusinessApproved

FROM base;


CREATE VIEW "vw_prc_delivery_performance" AS
WITH order_completion AS (
    SELECT
        PurchaseOrderID,
        COUNT(*) AS OrderLineCount,

        SUM(
            CASE
                WHEN CompletionDate IS NOT NULL
                THEN 1 ELSE 0
            END
        ) AS CompletedLineCount,

        MAX(CompletionDate) AS LastCompletionDate

    FROM vw_prc_order_fulfilment

    GROUP BY PurchaseOrderID
),
base AS (
    SELECT
        o.PurchaseOrderID,
        o.SupplierID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.RecordedStatus,

        COALESCE(c.OrderLineCount, 0)
            AS OrderLineCount,

        COALESCE(c.CompletedLineCount, 0)
            AS CompletedLineCount,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN 1 ELSE 0
        END AS AllLinesCompleted,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN c.LastCompletionDate
        END AS CompletionDate

    FROM vw_prc_order_header o

    LEFT JOIN order_completion c
        ON c.PurchaseOrderID = o.PurchaseOrderID
)
SELECT
    *,

    CASE
        WHEN AllLinesCompleted = 0 THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeDelivery,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(OrderDate)
            AS INTEGER
        )
    END AS DeliveryLeadDays,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(ExpectedDeliveryDate)
            AS INTEGER
        )
    END AS DeliveryVarianceDays,

    0 AS BusinessApproved

FROM base;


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


CREATE VIEW "vw_prc_three_way_matching" AS
WITH invoice_quantity AS (
    SELECT
        GoodsReceiptLineID,

        SUM(
            CAST(
                ROUND(
                    CAST(Quantity AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        ) AS InvoicedQuantityScaled

    FROM vw_prc_invoice_line

    WHERE GoodsReceiptLineID IS NOT NULL

    GROUP BY GoodsReceiptLineID
),
checks AS (
    SELECT
        i.PILineID,
        i.PurchaseInvoiceID,
        i.POLineID,
        i.GoodsReceiptLineID,
        i.ItemID,
        i.SupplierID,
        i.InvoiceDate,
        i.Quantity AS InvoiceQuantity,
        i.UnitCostMinor AS InvoiceUnitCostMinor,

        o.UnitCostMinor AS OrderUnitCostMinor,
        o.OrderDate,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN o.POLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS PurchaseOrderLineFound,

        CASE
            WHEN r.GoodsReceiptLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS GoodsReceiptLineFound,

        CASE
            WHEN i.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS PurchaseOrderItemMatch,

        CASE
            WHEN i.ItemID = r.ItemID
            THEN 1 ELSE 0
        END AS ReceiptItemMatch,

        CASE
            WHEN i.SupplierID = o.SupplierID
            THEN 1 ELSE 0
        END AS SupplierMatch,

        CASE
            WHEN i.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS InvoiceOrderMatch,

        CASE
            WHEN r.POLineID = i.POLineID
            THEN 1 ELSE 0
        END AS ReceiptOrderLineMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS ReceiptOrderHeaderMatch,

        CASE
            WHEN o.OrderDate <= r.ReceiptDate
             AND r.ReceiptDate <= i.InvoiceDate
            THEN 1 ELSE 0
        END AS ChronologyMatch,

        q.InvoicedQuantityScaled / 100.0
            AS TotalQuantityInvoicedAgainstReceipt,

        CASE
            WHEN r.GoodsReceiptLineID IS NULL
            THEN NULL

            WHEN q.InvoicedQuantityScaled >
                CAST(
                    ROUND(
                        CAST(r.QuantityReceived AS REAL)
                        * 100,
                        0
                    ) AS INTEGER
                )
            THEN 1 ELSE 0

        END AS ReceiptQuantityExceeded

    FROM vw_prc_invoice_line i

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = i.POLineID

    LEFT JOIN vw_prc_receipt_line r
        ON r.GoodsReceiptLineID = i.GoodsReceiptLineID

    LEFT JOIN invoice_quantity q
        ON q.GoodsReceiptLineID = i.GoodsReceiptLineID
),
classified AS (
    SELECT
        *,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND GoodsReceiptLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND ReceiptItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
             AND ReceiptOrderLineMatch = 1
             AND ReceiptOrderHeaderMatch = 1
            THEN 1 ELSE 0
        END AS StructuralMatch,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
            THEN 1 ELSE 0
        END AS ComparablePrice

    FROM checks
)
SELECT
    *,

    CASE
        WHEN POLineID IS NULL
         AND GoodsReceiptLineID IS NULL
        THEN 'Non-PO invoice line'

        WHEN StructuralMatch = 1
        THEN 'Structural match'

        ELSE 'Structural exception'

    END AS Classification,

    CASE
        WHEN ComparablePrice = 1
        THEN InvoiceUnitCostMinor - OrderUnitCostMinor
    END AS UnitPriceVarianceMinor,

    0 AS BusinessApproved

FROM classified;


CREATE VIEW "vw_prc_purchase_price_variance" AS
WITH base AS (
    SELECT
        m.PILineID,
        m.PurchaseInvoiceID,
        m.POLineID,
        m.SupplierID,
        m.ItemID,
        m.InvoiceDate,
        m.InvoiceQuantity,
        m.InvoiceUnitCostMinor,
        o.UnitCostMinor AS OrderUnitCostMinor,
        m.ComparablePrice,
        m.StructuralMatch,

        CAST(
            ROUND(
                CAST(m.InvoiceQuantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM vw_prc_three_way_matching m

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = m.POLineID
),
calculated AS (
    SELECT
        *,

        CASE
            WHEN ComparablePrice = 1
            THEN
                (
                    InvoiceUnitCostMinor
                    - OrderUnitCostMinor
                ) * QuantityScaled
        END AS VarianceNumerator

    FROM base
)
SELECT
    *,

    CASE
        WHEN ComparablePrice = 0 THEN NULL

        WHEN VarianceNumerator >= 0
        THEN CAST(
            (VarianceNumerator + 50) / 100
            AS INTEGER
        )

        ELSE -CAST(
            (-VarianceNumerator + 50) / 100
            AS INTEGER
        )

    END AS PurchasePriceVarianceMinor,

    0 AS BusinessApproved

FROM calculated;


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


CREATE VIEW "vw_prc_monthly_order_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PurchaseOrderCount,

    COUNT(DISTINCT SupplierID)
        AS ActiveSupplierCount,

    SUM(OrderTotalMinor)
        AS RecordedCommitmentsMinor,

    AVG(OrderTotalMinor)
        AS AverageOrderValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_order_header

GROUP BY
    CalendarYear,
    CalendarMonth;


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

COMMIT;
