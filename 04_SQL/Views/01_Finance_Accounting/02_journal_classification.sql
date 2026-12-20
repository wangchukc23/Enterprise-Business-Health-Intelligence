CREATE VIEW "vw_fin_journal_classification" AS
SELECT
            JournalEntryID,
            EntryNumber,
            PostingDate,
            EntryType,
            Description,
            TotalAmount,
            CASE
                WHEN EntryType = 'Opening'
                    THEN 'Opening'
                WHEN EntryType IN (
                    'Year-End Close - P&L to Income Summary',
                    'Year-End Close - Income Summary to Retained Earnings'
                )
                    THEN 'Closing'
                ELSE 'Ordinary'
            END AS JournalClassification
        FROM JournalEntry;
