# Finance and Accounting Technical Certification

## Enterprise Business Health Intelligence

### Certification scope

This document establishes the technical and numerical reconciliation status of the Finance and Accounting analytical layer.

It does not constitute an external financial audit, formal accounting approval or certification of business financial statements.

## 1. Certification information

- Run ID: 20261210_052911_894336
- Certification date: 2026-12-10 05:33:10
- Production database SHA256: 794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0
- Technical reconciliation status: PASSED
- Financial reporting approval: NOT APPROVED

## 2. Implementation milestones

| Milestone | Technical status |
|---|---|
| Financial data and accounting assessment | Completed |
| Financial metric definition | Completed |
| Financial SQL view development | Completed |
| Financial precision validation | Completed |
| Financial analytical dataset preparation | Completed |
| Final financial reconciliation | Passed |

## 3. Analytical dataset inventory

| Dataset | Records | Validation |
|---|---:|---|
| fin_dim_account.csv | 104 | Passed |
| fin_dim_cost_centre.csv | 11 | Passed |
| fin_dim_reporting_period.csv | 38 | Passed |
| fin_fact_account_activity.csv | 2,247 | Passed |
| fin_fact_annual_income_statement.csv | 4 | Passed |
| fin_fact_cost_centre_expenses.csv | 396 | Passed |
| fin_fact_general_ledger.csv | 815,921 | Passed |
| fin_fact_management_expenses.csv | 1,152 | Passed |
| fin_fact_monthly_income_statement.csv | 38 | Passed |
| fin_fact_monthly_trial_balance.csv | 38 | Passed |
| fin_fact_quarterly_income_statement.csv | 13 | Passed |

The exported record count includes overlapping transaction and aggregate reporting grains.

## 4. Financial integrity controls

- General ledger records: 815,921
- Exact debit total: 731949908.31
- Exact credit total: 731949908.31
- Exact balance difference: 0.00
- Transaction-level mismatches: 0
- Financial SQL views: 8
- Analytical datasets: 11
- Validated dimensional relationships: 11
- Production database unchanged: True
- Published analytical datasets unchanged: True

## 5. Provisional annual financial results

Reporting currency remains unconfirmed. Amounts are expressed in source monetary units.

| Fiscal year | Observed periods | Net revenue | Gross profit | Operating profit | Profit before tax |
|---|---:|---:|---:|---:|---:|
| 2024 | 12 | 27358232.61 | 11153796.02 | 5120062.53 | 5110308.27 |
| 2025 | 12 | 29385164.54 | 11551359.38 | 5195867.83 | 5134354.71 |
| 2026 | 12 | 29731057.92 | 11096754.29 | 4625057.71 | 4503611.24 |
| 2027 | 2 | 0.00 | 0.00 | 0.00 | 0.00 |

Observed periods do not independently establish complete fiscal years.

## 6. Financial KPI readiness

| KPI | Technical readiness |
|---|---|
| Recognised revenue | Technically reconciled - provisional |
| Cost of goods sold | Technically reconciled - provisional |
| Gross profit | Technically reconciled - provisional |
| Gross profit margin | Technically reconciled - provisional |
| Operating expenses | Technically reconciled - provisional |
| Operating profit | Technically reconciled - provisional |
| Budget variance | Deferred |
| Accounts receivable outstanding | Deferred |
| Accounts payable outstanding | Deferred |
| Cash balance | Deferred |
| Outstanding debt | Deferred |
| Current ratio | Deferred |

Six financial KPIs are technically reconciled under provisional definitions.
Six financial KPIs remain deferred.
No financial KPI has received formal business certification.

## 7. Outstanding financial risks

| Risk | Proposed severity | Recommended mitigation |
|---|---|---|
| FIN-R01: Financial reporting currency remains unconfirmed. | High | Confirm reporting currency from authoritative dataset documentation. |
| FIN-R02: Financial account categories and management expense classifications remain provisional. | High | Review chart-of-accounts classifications and management expense mappings. |
| FIN-R03: Budget and BudgetLine reconciliation remains unresolved. Budget variance is excluded. | High | Reconcile Budget and BudgetLine definitions before calculating budget variance. |
| FIN-R04: Observed reporting periods do not independently establish complete fiscal years. | Medium | Confirm fiscal period completeness before year-over-year reporting. |
| FIN-R05: Calculated profit before tax remains subject to accounting definition approval. | High | Obtain approval of profit before tax definition. |
| FIN-R06: Monthly trial balance represents monthly ledger movements rather than cumulative closing balances. | High | Develop and reconcile cumulative account balances before balance sheet reporting. |
| FIN-R07: JournalEntry.TotalAmount accounting definition remains subject to reconciliation. | Medium | Establish JournalEntry.TotalAmount semantics and reconcile against journal postings. |
| FIN-R08: Actual Excel and Power BI import and calculation testing remains pending. | Medium | Test actual Excel and Power BI imports, data types and calculations. |
| FIN-R09: Formal business rounding policy remains unapproved. | Medium | Document and approve formal rounding rules. |
| FIN-R10: Quarterly and annual income statement facts are standalone aggregate datasets. They must not be joined directly to a non-unique fiscal month dimension using QuarterKey or FiscalYear. | Medium | Create unique quarter/year dimensions if aggregate fact relationships are required. |
| FIN-R11: Transaction, account activity, income statement and cost expense facts represent overlapping financial activity at different grains. Do not sum monetary values across these facts. | High | Use appropriate fact grains and prevent cross-fact monetary double counting. |
| FIN-R12: The unallocated cost centre member is an analytical dimension member, not an original business entity. | Low | Retain the unallocated analytical member and disclose its non-source status. |

## 8. Financial calculation standards

Authoritative monetary calculations use validated integer minor units with a scaling factor of 100.

Financial ratios must be recalculated from aggregated monetary measures rather than averaging precomputed percentages.

Opening and closing journal entries are excluded from provisional operating performance measures.

The monthly trial balance represents monthly ledger movements, not cumulative closing balances.

## 9. Analytical modelling requirements

Dimension-to-fact relationships have been technically validated.

Actual Power BI semantic model relationships and Excel calculation compatibility remain subject to application-level testing.

Transaction and aggregate fact tables must not be combined in a manner that duplicates financial activity.

## 10. Certification conclusion

The Finance and Accounting analytical layer has passed final technical reconciliation.

The project is ready to proceed to Sales and Customer Management SQL analytical development.

Outstanding financial business review requirements remain open and must be retained throughout subsequent analytical stages.
