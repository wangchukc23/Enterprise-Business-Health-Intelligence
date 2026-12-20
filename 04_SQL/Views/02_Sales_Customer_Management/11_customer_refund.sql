-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_customer_refund
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_customer_refund" AS
SELECT
            r.*,
        CAST(ROUND(CAST(r."Amount" AS REAL) * 100, 0) AS INTEGER) AS "AmountMinor",
            CAST(strftime('%Y', r.RefundDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', r.RefundDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CustomerRefund AS r;
