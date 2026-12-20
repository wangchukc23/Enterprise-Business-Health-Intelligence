CREATE VIEW "vw_fin_monthly_trial_balance" AS
SELECT
            FiscalYear,
            FiscalPeriod,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS BalanceDifferenceMinor,
            CASE
                WHEN SUM(DebitMinor - CreditMinor) = 0
                    THEN 1
                ELSE 0
            END AS PeriodBalanced,
            'Monthly ledger movement' AS BalanceScope
        FROM vw_fin_general_ledger
        GROUP BY FiscalYear, FiscalPeriod;
