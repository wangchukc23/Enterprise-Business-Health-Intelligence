-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_invoice_line
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_invoice_line" AS
SELECT
            l.*,
        CAST(ROUND(CAST(l."BaseListPrice" AS REAL) * 100, 0) AS INTEGER) AS "BaseListPriceMinor",
        CAST(ROUND(CAST(l."UnitPrice" AS REAL) * 100, 0) AS INTEGER) AS "UnitPriceMinor",
        CAST(ROUND(CAST(l."LineTotal" AS REAL) * 100, 0) AS INTEGER) AS "LineTotalMinor",
            i.InvoiceDate,
            i.CustomerID,
            i.SalesOrderID,
            i.CustomerSegment,
            i.Region,
            i.Status AS InvoiceStatus,
            i.CalendarYear,
            i.CalendarMonth,
            CASE
                WHEN p.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesInvoiceLine AS l

        LEFT JOIN vw_sales_invoice_header AS i
          ON l.SalesInvoiceID = i.SalesInvoiceID

        LEFT JOIN Item AS p
          ON l.ItemID = p.ItemID;
