# Enterprise Financial Calculation Standards

## 1. Purpose

These standards establish the technical calculation
requirements for the Enterprise Business Health
Intelligence project.

They apply to ledger-derived monetary measures used
in Python, SQLite, Excel and Power BI.

## 2. Monetary Storage

- Preserve original monetary values as exact source text.
- Use Python Decimal for source monetary interpretation.
- Represent validated two-decimal monetary amounts
  using integer minor units.
- Use a scaling factor of 100 for the assessed ledger.
- Do not interpret minor units as a particular currency
  until reporting currency is confirmed.
- Do not assume that all other monetary source columns
  use the same scale without separate validation.

## 3. Aggregation

- Aggregate monetary values using scaled integers.
- Verify signed 64-bit overflow safety before SQL SUM.
- Do not use floating-point totals as authoritative
  financial amounts.
- Reconcile monthly, quarterly and annual totals.
- Derive higher-level financial totals from validated
  component measures.

## 4. Financial Formulas

Net Revenue = Gross Revenue - Revenue Deductions

Gross Profit = Net Revenue - Cost of Goods Sold

Operating Profit = Gross Profit - Operating Expenses

Calculated Profit Before Tax =
Operating Profit + Other Income + Other Gains or Losses
- Other Expenses

These formulas retain the provisional financial account
classification established during Stage 4.7.2.

## 5. Financial Ratios

Gross Profit Margin =
Gross Profit / Net Revenue * 100

Operating Profit Margin =
Operating Profit / Net Revenue * 100

- Recalculate ratios from aggregated monetary values.
- Do not average monthly margin percentages to obtain
  annual margins.
- Return missing values when net revenue is zero
  or negative under the current analytical policy.
- Preserve calculation precision until presentation.

## 6. Rounding

- Do not round already validated integer minor units.
- Avoid unnecessary intermediate rounding.
- Round only at the presentation stage unless a
  documented accounting rule requires otherwise.
- ROUND_HALF_UP is the proposed presentation policy.
- Formal business rounding policy remains unapproved.

## 7. Python

Use:

    from decimal import Decimal

Construct monetary values from exact source text.

    amount = Decimal("1250.45")

    minor_units = int(amount * 100)

Validate the source scale before conversion.

## 8. SQLite

Use validated integer minor-unit columns for SUM.

    SELECT SUM(NetRevenueMinor)
    FROM vw_fin_monthly_income_statement;

Use floating-point division only for approximate ratios
or presentation where appropriate.

## 9. Excel

- Import minor-unit amounts as numeric whole numbers.
- Verify that integer calculations remain within
  the conservative 15-digit precision range.
- Sum minor-unit values before dividing by 100.
- Use number formatting for presentation.
- Actual Excel import and formula testing is pending.

## 10. Power BI

- Import minor-unit monetary columns as Whole Number.
- Consider Fixed Decimal Number for compatible
  decimal monetary values.
- Recalculate ratios from aggregated measures.
- Do not average precomputed margin columns.
- Verify DAX numeric type behaviour and overflow safety.
- Actual Power BI import and DAX testing is pending.

## 11. Reporting Periods

- Fiscal quarters are derived from fiscal periods 1–12.
- Three observed periods indicate observed quarter
  coverage, not independently confirmed completeness.
- Twelve observed periods indicate observed annual
  coverage, not independently confirmed completeness.
- Partial reporting periods must be clearly identified.

## 12. Certification Scope

These standards establish technical precision and
aggregation requirements only.

They do not establish:

- Reporting currency.
- Formal accounting approval.
- Certified financial KPIs.
- Budget variance approval.
- Audited financial statements.
- Actual Excel or Power BI execution compatibility.

The outstanding business review requirements must
remain documented.

Validation run: 20261210_045902_902821
