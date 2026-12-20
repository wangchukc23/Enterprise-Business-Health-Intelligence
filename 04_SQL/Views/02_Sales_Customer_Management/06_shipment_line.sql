-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_shipment_line
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_shipment_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."ExtendedStandardCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedStandardCostMinor",
            s.SalesOrderID,
            s.ShipmentDate,
            s.DeliveryDate,
            s.WarehouseID,
            s.Status AS ShipmentStatus,
            o.CustomerID,
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.ItemID AS OrderedItemID,
            CASE
                WHEN l.ItemID = o.ItemID THEN 1
                ELSE 0
            END AS OrderItemMatched,
            'Provisional' AS ReportingStatus
        FROM ShipmentLine AS l

        LEFT JOIN Shipment AS s
          ON l.ShipmentID = s.ShipmentID

        LEFT JOIN vw_sales_order_line AS o
          ON l.SalesOrderLineID = o.SalesOrderLineID;
