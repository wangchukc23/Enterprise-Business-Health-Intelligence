-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_commission_adjustment
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_commission_adjustment" AS
SELECT
            a.*,
        CAST(ROUND(CAST(a."CommissionBaseReductionAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionBaseReductionAmountMinor",
        CAST(ROUND(CAST(a."CommissionAdjustmentAmount" AS REAL) * 100, 0) AS INTEGER) AS "CommissionAdjustmentAmountMinor",
            CAST(strftime('%Y', a.AdjustmentDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', a.AdjustmentDate) AS INTEGER)
                AS CalendarMonth,
            'Recorded source sign retained'
                AS AdjustmentSignPolicy,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAdjustment AS a;
