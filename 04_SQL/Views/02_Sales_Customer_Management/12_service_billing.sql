-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_service_billing
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_service_billing" AS
SELECT
            b.*,
        CAST(ROUND(CAST(b."HourlyRate" AS REAL) * 100, 0) AS INTEGER) AS "HourlyRateMinor",
        CAST(ROUND(CAST(b."LineAmount" AS REAL) * 100, 0) AS INTEGER) AS "LineAmountMinor",
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,
            e.Status AS EngagementStatus,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM ServiceBillingLine AS b

        LEFT JOIN ServiceEngagement AS e
          ON b.ServiceEngagementID
           = e.ServiceEngagementID;
