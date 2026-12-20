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
