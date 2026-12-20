
-- ============================================================
-- PROJECT: Enterprise Business Health Intelligence
-- STAGE 4.1: SQLite Database Initialisation
-- DATABASE: enterprise_business_health.db
-- ============================================================

-- Enable foreign-key enforcement for this connection

PRAGMA foreign_keys = ON;

-- Create project metadata table

CREATE TABLE IF NOT EXISTS audit_project_metadata (

    metadata_id INTEGER PRIMARY KEY,

    project_name TEXT NOT NULL,

    dataset_name TEXT NOT NULL,

    database_engine TEXT NOT NULL,

    expected_tables INTEGER NOT NULL,

    expected_records INTEGER NOT NULL,

    expected_columns INTEGER NOT NULL,

    database_created_at TEXT NOT NULL,

    project_status TEXT NOT NULL

);

-- Register enterprise project information

INSERT OR IGNORE INTO audit_project_metadata (

    metadata_id,
    project_name,
    dataset_name,
    database_engine,
    expected_tables,
    expected_records,
    expected_columns,
    database_created_at,
    project_status

)

VALUES (

    1,
    'Enterprise Business Health Intelligence',
    'Charles River Home Furnishings',
    'SQLite',
    82,
    2270230,
    922,
    CURRENT_TIMESTAMP,
    'Database initialised'

);

-- Create database loading audit table

CREATE TABLE IF NOT EXISTS audit_data_loading (

    load_id INTEGER PRIMARY KEY,

    table_name TEXT NOT NULL,

    source_file TEXT NOT NULL,

    expected_records INTEGER,

    loaded_records INTEGER,

    load_started_at TEXT,

    load_completed_at TEXT,

    load_status TEXT NOT NULL,

    error_message TEXT

);

-- Create database validation audit table

CREATE TABLE IF NOT EXISTS audit_database_validation (

    validation_id INTEGER PRIMARY KEY,

    validation_stage TEXT NOT NULL,

    validation_test TEXT NOT NULL,

    expected_result TEXT,

    actual_result TEXT,

    validation_status TEXT NOT NULL,

    validated_at TEXT DEFAULT CURRENT_TIMESTAMP

);

-- Verify SQLite version

SELECT sqlite_version() AS sqlite_version;

-- Verify project metadata

SELECT *
FROM audit_project_metadata;

-- Verify database tables

SELECT
    name AS table_name,
    type AS object_type
FROM sqlite_master
WHERE type = 'table'
ORDER BY name;