-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_commission_accrual
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_commission_accrual" AS
SELECT
            a.*,
        CAST(ROUND(CAST(a."CommissionBaseAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionBaseAmountMinor",
        CAST(ROUND(CAST(a."CommissionAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionAmountMinor",
            CAST(strftime('%Y', a.AccrualDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', a.AccrualDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAccrual AS a;
