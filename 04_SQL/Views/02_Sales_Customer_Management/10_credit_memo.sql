-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_credit_memo
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_credit_memo" AS
SELECT
            c.*,
        CAST(ROUND(CAST(c."SubTotal" AS REAL) * 100, 0) AS INTEGER) AS "SubTotalMinor",
        CAST(ROUND(CAST(c."FreightCreditAmount" AS REAL) * 100, 0) AS INTEGER) AS "FreightCreditAmountMinor",
        CAST(ROUND(CAST(c."TaxAmount" AS REAL) * 100, 0) AS INTEGER) AS "TaxAmountMinor",
        CAST(ROUND(CAST(c."GrandTotal" AS REAL) * 100, 0) AS INTEGER) AS "GrandTotalMinor",
            CAST(strftime('%Y', c.CreditMemoDate) AS INTEGER)
                AS CalendarYear,
            CAST(strftime('%m', c.CreditMemoDate) AS INTEGER)
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CreditMemo AS c;
