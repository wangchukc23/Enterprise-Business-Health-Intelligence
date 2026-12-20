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
