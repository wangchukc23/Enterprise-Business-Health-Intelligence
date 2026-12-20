# Financial Analytical Data Model

## Purpose

This analytical layer supports departmental exploratory
analysis, financial modelling and executive reporting
for the Enterprise Business Health Intelligence project.

## Data Architecture

The financial datasets were prepared from the
validated production SQLite database.

The analytical layer contains three dimension tables
and eight fact tables.

## Dimension Tables

### fin_dim_account

Grain: One row per financial account.

Primary key: AccountID.

Financial classifications remain provisional.

### fin_dim_reporting_period

Grain: One row per observed fiscal month.

Primary key: PeriodKey.

Fiscal quarters are derived from fiscal periods.

Observed periods do not establish independently
confirmed fiscal period completeness.

### fin_dim_cost_centre

Grain: One row per source cost centre, plus an
analytical unallocated member.

Primary key: CostCenterKey.

The reserved __UNALLOCATED__ key represents
transactions without a source cost centre.

It is not an original business entity.

## Fact Tables

### fin_fact_general_ledger

Transaction-level financial activity.

Primary key: GLEntryID.

Includes opening, closing and ordinary entries.

### fin_fact_account_activity

Account and fiscal month financial movements.

Primary key: AccountID + PeriodKey.

### fin_fact_monthly_trial_balance

Monthly ledger debit and credit movements.

Primary key: PeriodKey.

This is not a cumulative closing trial balance.

### fin_fact_monthly_income_statement

Monthly provisional financial performance.

Primary key: PeriodKey.

Opening and closing entries are excluded from
period earnings.

### fin_fact_quarterly_income_statement

Quarterly provisional financial performance.

Primary key: QuarterKey.

### fin_fact_annual_income_statement

Annual provisional financial performance.

Primary key: FiscalYear.

### fin_fact_cost_centre_expenses

Ordinary operating expenses and cost of goods sold
by fiscal month and cost centre.

Primary key: PeriodKey + CostCenterKey.

### fin_fact_management_expenses

Ordinary operating expenses by fiscal month,
cost centre and management expense category.

Primary key:

PeriodKey + CostCenterKey + ManagementExpenseCategory.

## Monetary Precision

Columns ending in Minor contain validated integer
minor units.

The ledger uses a scaling factor of 100.

Columns ending in Amount provide formatted decimal
amounts for presentation.

Authoritative monetary calculations must use
integer minor-unit columns.

Do not aggregate both the Minor and Amount versions
of the same financial measure.

Reporting currency remains unconfirmed.

## Financial Ratios

Gross profit margin and operating profit margin
must be recalculated from aggregated monetary amounts.

Do not average precomputed monthly percentages.

The exported percentage columns use percentage
points, for example 25.0 represents 25 percent.

When creating Power BI measures formatted as
Percentage, use a decimal ratio such as 0.25.

## Power BI Modelling

Use dimension-to-fact relationships where supported
by the relationship validation register.

Use single-direction filtering for one-to-many
dimension relationships.

Power BI one-to-one relationships may require
bidirectional filtering. Review these relationships
during actual semantic model implementation.

Do not create direct relationships between
transaction-level and aggregate fact tables.

Use the monthly income statement as the primary
source for financial performance reporting.

Quarterly and annual facts are standalone
reconciliation and reporting datasets.

Do not connect these aggregate facts to a
non-unique monthly dimension using FiscalYear
or QuarterKey.

If required, create separate unique year and
quarter dimensions during semantic modelling.

## Double Counting Prevention

The ledger, account activity, trial balance,
income statements and expense facts represent
overlapping financial activity at different grains.

Do not append these facts into one monetary table.

Do not sum the same financial measure across
multiple fact tables.

## Excel Import

Import identifiers as text.

Import minor-unit monetary columns as whole numbers.

Import presentation amounts using explicitly
controlled numeric types.

Actual Excel import and calculation validation
remains pending.

## Power BI Import

Import identifiers as Text.

Import minor-unit monetary columns as Whole Number.

Use Fixed Decimal Number for compatible
presentation amounts.

Use Decimal Number for approximate ratios.

Disable automatic summarisation for identifiers,
period numbers, flags and precomputed percentages.

Actual Power BI import and DAX validation
remains pending.

## Certification Scope

The analytical datasets are technically reconciled.

This does not establish:

- Confirmed reporting currency.
- Formal accounting approval.
- Audited financial statements.
- Certified business KPIs.
- Approved budget variance.
- Independently confirmed fiscal year completeness.
- Actual Excel or Power BI application compatibility.

The outstanding financial business review
requirements remain applicable.


## Validation Run

Run ID: 20261210_050810_529617

Production SHA256: 794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0
