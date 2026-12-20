-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_order_header
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_order_header" AS
SELECT
            o.*,
        CAST(ROUND(CAST(o."OrderTotal" AS REAL) * 100, 0) AS INTEGER) AS "OrderTotalMinor",
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            c.Industry,
            CAST(strftime('%Y', o.OrderDate) AS INTEGER) AS CalendarYear,
            CAST(strftime('%m', o.OrderDate) AS INTEGER) AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesOrder AS o

        LEFT JOIN vw_sales_customer AS c
          ON o.CustomerID = c.CustomerID;
