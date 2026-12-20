-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_commission_payment
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_commission_payment" AS
SELECT
            p.*,
        CAST(ROUND(CAST(p."GrossAccrualAmount" AS REAL) * 100, 0) AS INTEGER) AS "GrossAccrualAmountMinor",
        CAST(ROUND(CAST(p."AdjustmentAmount" AS REAL) * 100, 0) AS INTEGER) AS "AdjustmentAmountMinor",
        CAST(ROUND(CAST(p."NetPaymentAmount" AS REAL) * 100, 0) AS INTEGER) AS "NetPaymentAmountMinor",
            CAST(strftime('%Y', p.PaymentDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', p.PaymentDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionPayment AS p;
