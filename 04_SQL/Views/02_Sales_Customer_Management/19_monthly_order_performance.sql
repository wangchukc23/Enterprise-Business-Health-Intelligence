-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_monthly_order_performance
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_monthly_order_performance" AS
SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedPurchasingCustomers,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE

                WHEN COUNT(*) > 0

                THEN
                    SUM(OrderTotalMinor)
                    / (100.0 * COUNT(*))

                ELSE NULL

            END AS DiagnosticAverageOrderValue,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CalendarYear,
            CalendarMonth;
