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
