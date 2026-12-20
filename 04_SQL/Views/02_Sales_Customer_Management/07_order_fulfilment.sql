-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_order_fulfilment
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_order_fulfilment" AS
WITH shipment_aggregation AS (

            SELECT
                SalesOrderLineID,
                COUNT(*) AS ShipmentLineCount,
                COUNT(DISTINCT ShipmentID)
                    AS ShipmentCount,

                SUM(
                    CAST(QuantityShipped AS REAL)
                ) AS ShippedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ShippedStandardCostMinor,

                MIN(ShipmentDate)
                    AS FirstShipmentDate,

                MAX(ShipmentDate)
                    AS LastShipmentDate,

                MAX(DeliveryDate)
                    AS LastObservedDeliveryDate

            FROM vw_sales_shipment_line

            GROUP BY SalesOrderLineID

        ),

        fulfilment AS (

            SELECT
                o.SalesOrderLineID,
                o.SalesOrderID,
                o.CustomerID,
                o.ItemID,
                o.OrderDate,
                o.RequestedDeliveryDate,
                o.OrderStatus,
                o.CalendarYear,
                o.CalendarMonth,

                CAST(o.Quantity AS REAL)
                    AS OrderedQuantity,

                COALESCE(s.ShippedQuantity, 0)
                    AS ShippedQuantity,

                COALESCE(s.ShipmentLineCount, 0)
                    AS ShipmentLineCount,

                COALESCE(s.ShipmentCount, 0)
                    AS ShipmentCount,

                COALESCE(
                    s.ShippedStandardCostMinor, 0
                ) AS ShippedStandardCostMinor,

                s.FirstShipmentDate,
                s.LastShipmentDate,
                s.LastObservedDeliveryDate

            FROM vw_sales_order_line AS o

            LEFT JOIN shipment_aggregation AS s
              ON o.SalesOrderLineID
               = s.SalesOrderLineID

        )

        SELECT
            *,

            MAX(
                OrderedQuantity - ShippedQuantity,
                0
            ) AS UnshippedQuantity,

            CASE

                WHEN OrderedQuantity <= 0
                    THEN 'Nonpositive order quantity'

                WHEN ShipmentLineCount = 0
                    THEN 'No observed shipment'

                WHEN ShippedQuantity >
                     OrderedQuantity + 0.000001
                    THEN 'Overshipped'

                WHEN ShippedQuantity >=
                     OrderedQuantity - 0.000001
                    THEN 'Fully shipped'

                ELSE 'Partially shipped'

            END AS FulfilmentClassification,

            CASE

                WHEN OrderedQuantity > 0

                THEN ROUND(
                    100.0 *
                    MIN(
                        ShippedQuantity,
                        OrderedQuantity
                    ) / OrderedQuantity,
                    6
                )

                ELSE NULL

            END AS DiagnosticFulfilmentPct,

            'Item-level diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM fulfilment;
