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
