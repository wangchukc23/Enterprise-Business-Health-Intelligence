CREATE VIEW "vw_fin_general_ledger" AS
SELECT
            g.GLEntryID,
            g.PostingDate,
            g.FiscalYear,
            g.FiscalPeriod,
            g.AccountID,
            a.AccountNumber,
            a.AccountName,
            a.AccountType,
            a.AccountSubType,
            a.NormalBalance,
            a.FinancialCategory,
            a.FinancialStatement,
            a.ManagementExpenseCategory,
            g.CostCenterID,
            CASE
                WHEN g.CostCenterID IS NULL
                    THEN 'Unallocated'
                WHEN c.CostCenterID IS NULL
                    THEN 'Unmatched cost centre'
                ELSE COALESCE(
                    c."CostCenterName",
                    g.CostCenterID
                )
            END AS CostCenterName,
            g.VoucherType,
            g.VoucherNumber,
            g.SourceDocumentType,
            g.SourceDocumentID,
            g.SourceLineID,
            j.JournalEntryID,
            j.EntryType,
            CASE
                WHEN (
                    g.SourceDocumentType = 'JournalEntry'
                    OR g.VoucherType = 'JournalEntry'
                )
                AND j.JournalEntryID IS NULL
                    THEN 'Unmatched Journal'
                ELSE COALESCE(
                    j.JournalClassification,
                    'Ordinary'
                )
            END AS TransactionClassification,
            g.Debit AS OriginalDebit,
            g.Credit AS OriginalCredit,
            CAST(ROUND(CAST(g.Debit AS REAL) * 100, 0) AS INTEGER) AS DebitMinor,
            CAST(ROUND(CAST(g.Credit AS REAL) * 100, 0) AS INTEGER) AS CreditMinor,
            g.Description
        FROM GLEntry g
        LEFT JOIN vw_fin_account_mapping a
            ON g.AccountID = a.AccountID
        LEFT JOIN vw_fin_journal_classification j
            ON g.SourceDocumentID = j.JournalEntryID
            AND (
                g.SourceDocumentType = 'JournalEntry'
                OR g.VoucherType = 'JournalEntry'
            )
        LEFT JOIN CostCenter c
            ON g.CostCenterID = c.CostCenterID;
