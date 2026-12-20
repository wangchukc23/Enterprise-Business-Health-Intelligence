CREATE VIEW "vw_fin_account_activity" AS
SELECT
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS NetDebitMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Opening'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OpeningMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Closing'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS ClosingMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Ordinary'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OrdinaryMovementMinor
        FROM vw_fin_general_ledger
        GROUP BY
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory;
