-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_monthly_invoice_performance
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_monthly_invoice_performance" AS
SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS InvoiceCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedInvoicedCustomers,

            SUM(SubTotalMinor)
                AS RecordedInvoiceSubtotalMinor,

            SUM(FreightAmountMinor)
                AS RecordedFreightMinor,

            SUM(TaxAmountMinor)
                AS RecordedTaxMinor,

            SUM(GrandTotalMinor)
                AS RecordedInvoiceGrandTotalMinor,

            MIN(InvoiceDate)
                AS FirstObservedInvoiceDate,

            MAX(InvoiceDate)
                AS LastObservedInvoiceDate,

            'Commercial invoicing, not recognised revenue'
                AS MeasureScope,

            'All recorded invoice statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_invoice_header

        GROUP BY
            CalendarYear,
            CalendarMonth;
