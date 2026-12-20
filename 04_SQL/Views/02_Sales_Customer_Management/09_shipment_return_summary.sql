-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_shipment_return_summary
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_shipment_return_summary" AS
WITH return_aggregation AS (

            SELECT
                ShipmentLineID,

                COUNT(*) AS ReturnLineCount,

                SUM(
                    CAST(QuantityReturned AS REAL)
                ) AS ReturnedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ReturnedStandardCostMinor,

                MIN(ReturnDate)
                    AS FirstReturnDate,

                MAX(ReturnDate)
                    AS LastReturnDate

            FROM vw_sales_return_line

            GROUP BY ShipmentLineID

        )

        SELECT
            s.ShipmentLineID,
            s.ShipmentID,
            s.SalesOrderLineID,
            s.SalesOrderID,
            s.CustomerID,
            s.ItemID,
            s.ShipmentDate,
            s.DeliveryDate,

            CAST(s.QuantityShipped AS REAL)
                AS ShippedQuantity,

            COALESCE(r.ReturnedQuantity, 0)
                AS ReturnedQuantity,

            COALESCE(r.ReturnLineCount, 0)
                AS ReturnLineCount,

            s.ExtendedStandardCostMinor
                AS ShippedStandardCostMinor,

            COALESCE(
                r.ReturnedStandardCostMinor, 0
            ) AS ReturnedStandardCostMinor,

            r.FirstReturnDate,
            r.LastReturnDate,

            CASE

                WHEN CAST(
                    s.QuantityShipped AS REAL
                ) > 0

                THEN ROUND(

                    100.0 *
                    COALESCE(
                        r.ReturnedQuantity, 0
                    ) /

                    CAST(
                        s.QuantityShipped AS REAL
                    ),

                    6
                )

                ELSE NULL

            END AS DiagnosticReturnPct,

            'Shipment-line diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM vw_sales_shipment_line AS s

        LEFT JOIN return_aggregation AS r
          ON s.ShipmentLineID = r.ShipmentLineID;
