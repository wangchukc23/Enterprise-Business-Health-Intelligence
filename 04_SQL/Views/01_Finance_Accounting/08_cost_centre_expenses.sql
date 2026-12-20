CREATE VIEW "vw_fin_cost_centre_expenses" AS
WITH expenses AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName,
                COUNT(*) AS LedgerRecordCount,
                SUM(CASE
                    WHEN FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,
                SUM(CASE
                    WHEN FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor
            FROM vw_fin_general_ledger
            WHERE TransactionClassification = 'Ordinary'
            AND FinancialCategory IN (
                'Operating Expenses',
                'Cost of Goods Sold'
            )
            GROUP BY
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName
        )
        SELECT *,
            OperatingExpensesMinor + COGSMinor
                AS CombinedOperatingCostsMinor
        FROM expenses;
