# Enterprise Data Quality Assessment and Certification

**Project:** Enterprise Business Health Intelligence  
**Dataset:** Charles River Home Furnishings  
**Report Date:** 2026-12-08  
**Assessment Type:** Internal Project Quality Assurance  

## 1. Executive Summary

This report presents the results of the enterprise data
assessment, cleaning, standardisation, relationship validation
and independent reconciliation process undertaken for the
Enterprise Business Health Intelligence project.

The assessment covered 82 enterprise tables,
2,270,230 records, 922 attributes and
28,842,985 individual data cells across six business
departments.

The project reconciled 1,119,239 authorised
identifier changes and detected 0
unexpected cell modifications. A total of 16
of 16 project-defined data quality acceptance controls passed.

**Certification decision:** PASSED - INTERNAL PROJECT QUALITY CERTIFICATION

**SQL readiness:** READY TO BEGIN SQL IMPLEMENTATION WITH CONDITIONS

## 2. Assessment Objectives

- Preserve the integrity of original source datasets.
- Establish reliable enterprise primary-key candidates.
- Identify and technically validate relational dependencies.
- Standardise inconsistent identifiers using controlled rules.
- Preserve financial and numerical source representations.
- Prevent unauthorised imputation and record removal.
- Establish a traceable and reproducible transformation history.
- Prepare validated datasets for SQL implementation.

## 3. Dataset Scope

| Metric | Result |
|---|---:|
| Enterprise tables | 82 |
| Business departments | 6 |
| Source records | 2,270,230 |
| Source columns | 922 |
| Total cells assessed | 28,842,985 |
| Missing cells | 1,050,272 |
| Missing-value percentage | 3.6413% |

The dataset is an educational enterprise dataset. Findings
must not be represented as verified operating results of
an actual company.

## 4. Methodology

The data quality assessment was implemented in Python using
a structured, reproducible workflow.

The methodology included source profiling, SHA-256 file
fingerprinting, primary-key assessment, relationship discovery,
controlled identifier standardisation, data-type validation,
missing-value assessment and independent cell-level
reconciliation.

Raw source files were preserved separately from intermediate
and final processed datasets.

## 5. Enterprise Data Quality Scorecard

| Quality_Dimension | Metric | Actual_Value | Target_Value | Status | Interpretation |
| --- | --- | --- | --- | --- | --- |
| Integrity | Raw files verified | 82 | 82 | Passed | Original source fingerprints preserved |
| Integrity | Processed files verified | 82 | 82 | Passed | Final processed fingerprints preserved |
| Completeness | Tables preserved | 82 | 82 | Passed | All enterprise tables retained |
| Completeness | Records preserved | 2270230 | 2270230 | Passed | No source record loss |
| Completeness | Columns preserved | 922 | 922 | Passed | All source attributes retained |
| Reconciliation | Cells assessed | 28842985 | 28842985 | Passed | Complete cell-level reconciliation coverage |
| Reconciliation | Tables passing reconciliation | 82 | 82 | Passed | Table-level quality requirements satisfied |
| Reconciliation | Columns reconciled | 922 | 922 | Passed | Expected source values reconciled |
| Uniqueness | Valid primary-key candidates | 82 | 82 | Passed | Primary-key completeness and uniqueness |
| Transformation | Authorised identifier changes | 1119239 | 1119239 | Passed | Controlled identifier standardisation |
| Transformation | Unexpected cell changes | 0 | 0 | Passed | No unauthorised modifications detected |
| Transformation | Column transformation logs reconciled | 922 | 922 | Passed | Transformation auditability |
| Financial precision | Numeric columns preserved | 203 | 203 | Passed | Exact numeric source representation retained |
| Missing-value integrity | Missing cells preserved | 1050272 | 1050272 | Passed | No unauthorised imputation |
| Missing-value integrity | Columns preserving missing positions | 922 | 922 | Passed | Missing-value positions preserved |
| Referential integrity | Existing relationships validated | 98 | 98 | Passed | Existing proposed relationships revalidated |
| Referential integrity | Conditional relationships validated | 12 | 12 | Passed | Technical validation only |
| Referential integrity | Exact join validations | 110 | 110 | Passed | Exact populated-string matching |
| Governance | Acceptance controls passed | 16 | 16 | Passed | Project-defined control compliance |
| Governance | Reconciliation exceptions | 0 | 0 | Passed | No unresolved reconciliation failures |

## 6. Departmental Data Quality Profiles

| Business Department | Tables | Records | Columns | Missing Values | Valid Primary Keys | Reconciliation Pass Rate |
| --- | --- | --- | --- | --- | --- | --- |
| Finance, Accounting & Corporate Assets | 12 | 884,371 | 136 | 3.46% | 12 | 100.00% |
| Human Resources, Time & Payroll | 14 | 433,780 | 166 | 6.71% | 14 | 100.00% |
| Inventory, Demand & Supply Planning | 7 | 194,877 | 106 | 0.13% | 7 | 100.00% |
| Manufacturing & Production | 15 | 329,249 | 131 | 1.32% | 15 | 100.00% |
| Procurement & Accounts Payable | 9 | 247,407 | 95 | 3.89% | 9 | 100.00% |
| Sales, Customer & Service Management | 25 | 180,546 | 288 | 4.98% | 25 | 100.00% |

Missing-value percentages describe observed source completeness.
They do not independently establish departmental business
performance or overall business health.

## 7. Transformation Audit

| Transformation | Affected_Columns | Changed_Cells | Authorisation | Validation_Status |
| --- | --- | --- | --- | --- |
| Identifier standardisation | 12 | 1119239 | Controlled approved rules | Reconciled |
| ISO date conversion | 0 | 0 | Verified temporal rules | Reconciled |
| Unchanged source values | 910 | 0 | Preservation policy | Reconciled |
| Unexpected modifications | 0 | 0 | Not permitted | None detected |

The transformation process retained
96.12% of source
cells without modification.

Authorised transformations accounted for
3.88%
of assessed cells.

No additional transformation is required solely to increase
the number of cleaned attributes.

## 8. Relationship Validation

| Relationship Category | Count |
|---|---:|
| Original candidates | 201 |
| Technically validated | 110 |
| Existing proposed SQL relationships | 98 |
| Recovered relationships requiring business review | 12 |
| Pending relationships | 91 |
| Exact join validations passed | 110 |
| Technical model participating tables | 82 |
| Technical connected components | 3 |

Technical validation establishes observed key compatibility.
It does not establish official business definitions,
permanent cardinality constraints or database-engine
compatibility.

## 9. Data Quality Acceptance Controls

| Control_ID | Quality_Dimension | Validation_Status | Evidence |
| --- | --- | --- | --- |
| DQ001 | Raw data integrity | Passed | All 82 raw file fingerprints reverified. |
| DQ002 | Table completeness | Passed | All 82 processed tables verified. |
| DQ003 | Column completeness | Passed | Source columns and column order preserved. |
| DQ004 | Record completeness | Passed | Original record counts reconciled. |
| DQ005 | Primary-key completeness | Passed | Independent primary-key checks include missing-value validation. |
| DQ006 | Primary-key uniqueness | Passed | Independent primary-key checks include uniqueness validation. |
| DQ007 | Identifier integrity | Passed | Every processed cell reconciled against authorised transformation rules. |
| DQ008 | Relationship integrity | Passed | Stage 3.5 relationship evidence reconciled against unchanged processed files. |
| DQ009 | Conditional relationships | Passed | Recovered relationships technically validated; business approval remains outstanding. |
| DQ010 | Financial precision | Passed | All 203 numeric source representations preserved exactly. |
| DQ011 | Missing-value integrity | Passed | Missing-value positions preserved; no imputation detected. |
| DQ012 | Duplicate records | Passed | Duplicate-row counts and expected source records preserved. |
| DQ013 | Date integrity | Passed | Temporal values preserved or reconciled against authorised date rules. |
| DQ014 | Exception management | Passed | All 91 pending relationships documented; 12 recovered relationships remain under review. |
| DQ015 | Transformation auditability | Passed | Independent transformation counts reconcile with previous transformation logs. |
| DQ016 | Processing errors | Passed | No unresolved reconciliation failures detected. |

## 10. Data Quality Risk Register

| Risk_ID | Risk_Category | Risk_Description | Priority | Mitigation | Status |
| --- | --- | --- | --- | --- | --- |
| R001 | Relationship governance | Recovered relationships require business review | High | Review business semantics before enforcement | Open |
| R002 | Referential integrity | Previously unresolved relationship candidates | High | Exclude from automatic enforcement | Controlled - review outstanding |
| R003 | Data completeness | Missing source values retained | Medium | Apply metric-specific missing-value policies | Open |
| R004 | Attribute availability | Entirely empty source columns | Medium | Exclude unsuitable attributes from calculations | Open |
| R005 | Metadata quality | Undetermined attribute definitions | Medium | Retain source text until definitions are reviewed | Open |
| R006 | Database compatibility | SQL data types and constraints remain untested | High | Test database types, collation and null handling | Open |
| R007 | Enterprise integration | Technical model contains separate components | Medium | Review component composition and valid join paths | Open |
| R008 | Analytical validity | Candidate business metrics not yet validated | High | Validate formulas, business grain and source fields | Open |
| R009 | Business coverage | Enterprise data coverage limitations | High | Report unsupported areas as not assessable | Open |
| R010 | External validity | Educational dataset rather than verified live company data | Medium | Disclose dataset provenance in all reports | Accepted limitation |

Risk priorities are preliminary project assessments rather
than independently measured probabilities or financial impacts.

## 11. SQL Implementation Readiness

| Readiness_Requirement | Evidence | Status | Next_Action |
| --- | --- | --- | --- |
| Processed datasets available | 82/82 verified | Ready | Load verified processed datasets |
| Primary-key candidates | 82/82 valid | Ready | Implement and test primary-key constraints |
| Column data-type mapping | 922/922 mappings | Ready for testing | Adapt mappings to selected database engine |
| Existing proposed relationships | 98 eligible relationships | Ready for testing | Review and test foreign-key constraints |
| Recovered relationships | 12 technically validated | Review required | Confirm business semantics |
| Pending relationships | 91 documented | Controlled exclusion | Do not enforce automatically |
| Exact join compatibility | 110/110 passed | Ready for testing | Validate actual SQL join behaviour |
| Financial precision | 203/203 columns preserved | Ready for testing | Verify exact decimal storage |
| Directed relationship cycles | 0 technical cycle members | Ready | Assess SQL dependencies and BI filter paths |
| Enterprise connectivity | 3 connected components | Review required | Investigate valid cross-process integration |
| Missing-value handling | 1,050,272 missing cells preserved | Ready for testing | Define explicit SQL NULL conversion rules |
| Data quality acceptance controls | 16/16 passed | Ready | Retain acceptance control evidence |

The readiness decision authorises progression to database
development and testing. It does not establish production
database readiness.

## 12. Business Coverage Limitations

The available dataset supports analysis of sales, finance,
procurement, manufacturing, inventory planning and workforce
processes.

However, comprehensive coverage of all enterprise functions
has not been established. Unsupported business functions
must be reported as not assessable rather than assigned
artificial performance scores.

The original coverage assessment is available in:

`02_Data/Reference/12_enterprise_data_gaps.csv`

## 13. Reproducibility and Audit Trail

The assessment was implemented through seven Python scripts:

1. `01_cleaning_strategy.py`
2. `02_identifier_standardisation.py`
3. `03_data_type_and_missing_values.py`
4. `04_enterprise_data_transformation.py`
5. `05_post_cleaning_validation.py`
6. `06_data_quality_reconciliation.py`
7. `07_final_data_quality_report.py`

Scripts are stored in:

`03_Python/02_Data_Cleaning/`

Detailed validation evidence is stored in:

`02_Data/Data_Quality_Reports/`

## 14. Conclusion

The enterprise data preparation process has been evaluated
against the project's defined technical acceptance criteria.

The final assessment records 16 passed
acceptance controls, 0 reconciliation
exceptions and 0 unexpected cell changes.

**Final decision:** PASSED - INTERNAL PROJECT QUALITY CERTIFICATION

**Next-stage readiness:** READY TO BEGIN SQL IMPLEMENTATION WITH CONDITIONS

Outstanding relationship semantics, database compatibility,
business metric definitions and data coverage limitations
must be addressed during subsequent project stages.
