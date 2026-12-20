CREATE VIEW "vw_fin_monthly_income_statement" AS
WITH monthly AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                MIN(PostingDate) AS FirstPostingDate,
                MAX(PostingDate) AS LastPostingDate,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Gross Operating Revenue'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS GrossRevenueMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Contra Revenue'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS RevenueDeductionsMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Income'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherIncomeMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Gains or Losses'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherGainsLossesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OtherExpensesMinor

            FROM vw_fin_general_ledger
            GROUP BY FiscalYear, FiscalPeriod
        ),
        revenue AS (
            SELECT *,
                GrossRevenueMinor - RevenueDeductionsMinor
                    AS NetRevenueMinor
            FROM monthly
        ),
        profit AS (
            SELECT *,
                NetRevenueMinor - COGSMinor
                    AS GrossProfitMinor,
                NetRevenueMinor - COGSMinor
                    - OperatingExpensesMinor
                    AS OperatingProfitMinor
            FROM revenue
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
            OperatingProfitMinor
                + OtherIncomeMinor
                + OtherGainsLossesMinor
                - OtherExpensesMinor
                AS ProfitBeforeTaxMinor,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM profit;
