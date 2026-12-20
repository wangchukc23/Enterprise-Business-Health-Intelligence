CREATE VIEW "vw_fin_annual_income_statement" AS
WITH annual AS (
            SELECT
                FiscalYear,
                COUNT(DISTINCT FiscalPeriod)
                    AS ObservedReportingPeriods,
                MIN(FirstPostingDate)
                    AS FirstPostingDate,
                MAX(LastPostingDate)
                    AS LastPostingDate,
                SUM(GrossRevenueMinor)
                    AS GrossRevenueMinor,
                SUM(RevenueDeductionsMinor)
                    AS RevenueDeductionsMinor,
                SUM(NetRevenueMinor)
                    AS NetRevenueMinor,
                SUM(COGSMinor)
                    AS COGSMinor,
                SUM(GrossProfitMinor)
                    AS GrossProfitMinor,
                SUM(OperatingExpensesMinor)
                    AS OperatingExpensesMinor,
                SUM(OperatingProfitMinor)
                    AS OperatingProfitMinor,
                SUM(OtherIncomeMinor)
                    AS OtherIncomeMinor,
                SUM(OtherGainsLossesMinor)
                    AS OtherGainsLossesMinor,
                SUM(OtherExpensesMinor)
                    AS OtherExpensesMinor,
                SUM(ProfitBeforeTaxMinor)
                    AS ProfitBeforeTaxMinor
            FROM vw_fin_monthly_income_statement
            GROUP BY FiscalYear
        )
        SELECT *,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * GrossProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS GrossProfitMarginPct,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * OperatingProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS OperatingProfitMarginPct,
            CASE
                WHEN ObservedReportingPeriods = 12
                    THEN '12 periods observed'
                ELSE 'Partial year coverage'
            END AS PeriodCoverage,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM annual;
