-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_customer
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_customer" AS
SELECT
            c.CustomerID,
            c.CustomerName,
            c.CustomerSegment,
            c.Industry,
            c.Region,
            c.City,
            c.State,
            c.Country,
            c.CustomerSince,
            c.SalesRepEmployeeID,
            c.PaymentTerms,
            c.IsActive,
            c.CreditLimit,
            CAST(ROUND(CAST(c.CreditLimit AS REAL) * 100, 0) AS INTEGER) AS CreditLimitMinor
        FROM Customer AS c;
