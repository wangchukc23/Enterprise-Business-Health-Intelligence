-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_customer_monthly_activity
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_customer_monthly_activity" AS
SELECT
            CustomerID,
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE
                WHEN COUNT(*) >= 2 THEN 1
                ELSE 0
            END AS MultipleOrdersInMonth,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CustomerID,
            CalendarYear,
            CalendarMonth;
