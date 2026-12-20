-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_return_line
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_return_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."ExtendedStandardCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedStandardCostMinor",
            r.ReturnDate,
            r.CustomerID,
            r.SalesOrderID,
            r.WarehouseID,
            r.ReasonCode,
            r.Status AS ReturnStatus,
            s.ShipmentDate,
            s.ItemID AS ShippedItemID,

            CASE
                WHEN l.ItemID = s.ItemID THEN 1
                ELSE 0
            END AS ShipmentItemMatched,

            'Provisional' AS ReportingStatus

        FROM SalesReturnLine AS l

        LEFT JOIN SalesReturn AS r
          ON l.SalesReturnID = r.SalesReturnID

        LEFT JOIN vw_sales_shipment_line AS s
          ON l.ShipmentLineID = s.ShipmentLineID;
