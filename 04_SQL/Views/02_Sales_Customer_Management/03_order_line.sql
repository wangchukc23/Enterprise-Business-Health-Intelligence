-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_order_line
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_order_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."BaseListPrice" AS REAL) * 100, 0) AS INTEGER) AS "BaseListPriceMinor",
        CAST(ROUND(CAST(l."UnitPrice" AS REAL) * 100, 0) AS INTEGER) AS "UnitPriceMinor",
        CAST(ROUND(CAST(l."LineTotal" AS REAL) * 100, 0) AS INTEGER) AS "LineTotalMinor",
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.CustomerID,
            o.CustomerSegment,
            o.Region,
            o.Status AS OrderStatus,
            o.CalendarYear,
            o.CalendarMonth,
            o.SalesRepEmployeeID,
            o.CostCenterID,
            CASE
                WHEN i.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesOrderLine AS l

        LEFT JOIN vw_sales_order_header AS o
          ON l.SalesOrderID = o.SalesOrderID

        LEFT JOIN Item AS i
          ON l.ItemID = i.ItemID;
