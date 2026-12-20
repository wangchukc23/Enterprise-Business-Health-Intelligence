-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_service_time
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_service_time" AS
SELECT
            t.*,
        CAST(ROUND(CAST(t."CostRateUsed" AS REAL) * 100, 0) AS INTEGER) AS "CostRateUsedMinor",
        CAST(ROUND(CAST(t."ExtendedCost" AS REAL) * 100, 0) AS INTEGER) AS "ExtendedCostMinor",
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,

            CAST(t.BillableHours AS REAL)
            + CAST(t.NonBillableHours AS REAL)
                AS TotalRecordedHours,

            CAST(strftime('%Y', t.WorkDate) AS INTEGER)
                AS CalendarYear,

            CAST(strftime('%m', t.WorkDate) AS INTEGER)
                AS CalendarMonth,

            'Provisional' AS ReportingStatus

        FROM ServiceTimeEntry AS t

        LEFT JOIN ServiceEngagement AS e
          ON t.ServiceEngagementID
           = e.ServiceEngagementID;
