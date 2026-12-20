CREATE VIEW "vw_prc_monthly_order_performance" AS
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PurchaseOrderCount,

    COUNT(DISTINCT SupplierID)
        AS ActiveSupplierCount,

    SUM(OrderTotalMinor)
        AS RecordedCommitmentsMinor,

    AVG(OrderTotalMinor)
        AS AverageOrderValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_order_header

GROUP BY
    CalendarYear,
    CalendarMonth;
