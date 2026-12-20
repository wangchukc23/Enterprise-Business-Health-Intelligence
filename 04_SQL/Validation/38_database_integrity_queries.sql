-- ============================================================
-- PROJECT: Enterprise Business Health Intelligence
-- STAGE 4.5: Database Integrity and Financial Precision
-- PURPOSE: Direct database integrity and storage inspection
-- ============================================================


-- QUERY 1: Database location

PRAGMA database_list;


-- QUERY 2: SQLite version

SELECT sqlite_version() AS SQLite_Version;


-- QUERY 3: Database encoding

PRAGMA encoding;


-- QUERY 4: Database page size

PRAGMA page_size;


-- QUERY 5: Database page count

PRAGMA page_count;


-- QUERY 6: Database free pages

PRAGMA freelist_count;


-- QUERY 7: Complete database integrity

PRAGMA integrity_check;


-- QUERY 8: Foreign-key integrity

PRAGMA foreign_key_check;


-- QUERY 9: Enterprise table and column counts

SELECT
    COUNT(DISTINCT m.name) AS Business_Tables,
    COUNT(p.name) AS Business_Columns
FROM main.sqlite_master AS m
JOIN pragma_table_info(m.name) AS p
WHERE m.type = 'table'
  AND m.name NOT GLOB 'sqlite_*'
  AND m.name NOT GLOB 'audit_*';


-- QUERY 10: Declared SQLite column-type distribution

SELECT
    UPPER(p.type) AS Declared_SQLite_Type,
    COUNT(*) AS Total_Columns
FROM main.sqlite_master AS m
JOIN pragma_table_info(m.name) AS p
WHERE m.type = 'table'
  AND m.name NOT GLOB 'sqlite_*'
  AND m.name NOT GLOB 'audit_*'
GROUP BY UPPER(p.type)
ORDER BY Total_Columns DESC;


-- QUERY 11: Primary-key storage type example

SELECT
    TYPEOF(CustomerID) AS Actual_Storage_Type,
    COUNT(*) AS Total_Records
FROM Customer
GROUP BY TYPEOF(CustomerID);


-- QUERY 12: General ledger primary-key and column inventory

SELECT
    name AS Column_Name,
    type AS Declared_Type,
    "notnull" AS Not_Null_Enforced,
    pk AS Primary_Key_Position
FROM pragma_table_info('GLEntry')
ORDER BY cid;


-- QUERY 13: Floating-point arithmetic demonstration
-- Demonstrates why REAL is not guaranteed to preserve
-- exact decimal arithmetic.

SELECT
    0.1 + 0.2 AS Floating_Point_Result,
    0.3 AS Expected_Decimal_Result,
    CASE
        WHEN (0.1 + 0.2) = 0.3
        THEN 'Exact comparison passed'
        ELSE 'Floating-point difference detected'
    END AS Precision_Assessment;


-- QUERY 14: Scaled-integer arithmetic demonstration

SELECT
    10 + 20 AS Total_Minor_Units,
    (10 + 20) / 100.0 AS Display_Value,
    CASE
        WHEN (10 + 20) = 30
        THEN 'Exact integer arithmetic passed'
        ELSE 'Validation failed'
    END AS Precision_Assessment;


-- QUERY 15: Database loading audit reconciliation

SELECT
    COUNT(DISTINCT table_name) AS Loaded_Tables,
    SUM(expected_records) AS Expected_Records,
    SUM(loaded_records) AS Loaded_Records,
    SUM(loaded_records) - SUM(expected_records)
        AS Record_Difference
FROM audit_data_loading
WHERE load_status = 'Loaded';


-- QUERY 16: Administrative project metadata

SELECT *
FROM audit_project_metadata;


