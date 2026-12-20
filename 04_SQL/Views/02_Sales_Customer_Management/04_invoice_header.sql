-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_invoice_header
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_invoice_header" AS
SELECT
            i.*,
        CAST(ROUND(CAST(i."SubTotal" AS REAL) * 100, 0) AS INTEGER) AS "SubTotalMinor",
        CAST(ROUND(CAST(i."FreightAmount" AS REAL) * 100, 0) AS INTEGER) AS "FreightAmountMinor",
        CAST(ROUND(CAST(i."TaxAmount" AS REAL) * 100, 0) AS INTEGER) AS "TaxAmountMinor",
        CAST(ROUND(CAST(i."GrandTotal" AS REAL) * 100, 0) AS INTEGER) AS "GrandTotalMinor",
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            CAST(strftime('%Y', i.InvoiceDate) AS INTEGER) AS CalendarYear,
            CAST(strftime('%m', i.InvoiceDate) AS INTEGER) AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesInvoice AS i

        LEFT JOIN vw_sales_customer AS c
          ON i.CustomerID = c.CustomerID;
