# Procurement Calculation Standards

## Document control

| Attribute | Value |
|---|---|
| Project | Enterprise Business Health Intelligence |
| Department | Procurement and Accounts Payable |
| Stage | 4.7.4.4 |
| Version | 1.0 |
| Validation run | 20261211_061022_680822 |
| Reporting cutoff | 2027-02-23 |
| Business approval | Outstanding |
| Enterprise reporting currency | Unconfirmed |

## 1. Purpose

This document establishes technical calculation and aggregation
standards for procurement analytical datasets, SQL queries,
Python analysis, Excel models and Power BI reports.

The standards do not constitute accounting-policy approval
or business KPI certification.

## 2. Monetary precision

- Preserve recorded source monetary values.
- Use integer minor units for additive monetary calculations.
- Use a multiplier of 100 for the validated source fields.
- Convert to major monetary units only for presentation.
- Use Decimal for independent financial calculations.
- Do not use floating-point values as authoritative
  monetary aggregation fields.
- Do not sum unit prices as monetary expenditure.
- Reporting currency remains unconfirmed.

## 3. Quantity precision

Quantity values are represented using scaled integers where
applicable. The validated scale multiplier is 100.

Quantity aggregation is permitted only within compatible
item and unit-of-measure groups.

Mixed-item totals used during technical reconciliation
are not approved business volume measures.

## 4. Purchase commitments

Purchase commitments represent recorded purchase order
header amounts.

Purchase order line totals reconcile to the header totals.
Do not add header totals and line totals together.

Recorded commitments must not be described as recognised
procurement expenditure.

## 5. Invoice calculations

Invoice subtotal equals the sum of recorded invoice lines.

Invoice grand total equals recorded subtotal plus tax.

Recorded source line totals remain unchanged when differences
are identified against quantity multiplied by unit cost.

## 6. Purchase price variance

Calculate comparable invoice-line variance using:

    (Invoice unit cost - Purchase order unit cost)
    multiplied by Invoice quantity

Round each eligible line to the nearest minor unit using
ROUND_HALF_UP, then aggregate the rounded line amounts.

Do not substitute aggregate rounding for line-level rounding.

Noncomparable lines retain null variance.

Currency and unit-of-measure comparability require
business approval.

## 7. Invoice balances and payment allocation

Eligible payments must reference the invoice, match its
supplier, occur on or after the invoice date and occur
on or before the reporting cutoff.

Signed balance equals invoice amount less eligible payments.

Outstanding balance equals the positive portion of the
signed balance.

Excess payment equals the positive portion of the
negative signed balance.

Outstanding and excess balances are reported separately.

The reporting cutoff is 2027-02-23.

These balances are diagnostic and are not certified
general-ledger accounts payable.

## 8. Supplier and period aggregation

Aggregate transactions to their correct grain before joining.

Do not average supplier percentages or monthly averages
without appropriate weighting.

Recalculate ratios from their underlying numerators and
denominators within the selected reporting context.

Distinct supplier counts must be recalculated after
applying filters.

## 9. Aggregation classification

| Measure | Classification | Technical method |
|---|---|---|
| Recorded purchase commitments | Additive | SUM |
| Purchase order line value | Additive | SUM |
| Recorded receipt cost | Additive | SUM |
| Invoice subtotal | Additive | SUM |
| Invoice tax | Additive | SUM |
| Invoice grand total | Additive | SUM |
| Invoice line value | Additive | SUM |
| Recorded disbursements | Additive | SUM |
| Allocated payments | Semi-additive | SUM within one cutoff |
| Outstanding invoice balance | Semi-additive | SUM within one cutoff |
| Excess payment | Semi-additive | SUM within one cutoff |
| Purchase price variance | Additive | SUM line-rounded amounts |
| Purchase order count | Additive across disjoint groups | COUNT DISTINCT |
| Active supplier count | Non-additive | COUNT DISTINCT |
| Average purchase order value | Non-additive | SUM commitments / SUM order count |
| Supplier concentration | Non-additive | Recalculate top-five ranking and total |
| On-time delivery percentage | Non-additive | SUM on-time orders / SUM completed orders |
| On-time settlement percentage | Non-additive | SUM on-time settled / SUM settled |
| Order fulfilment | Non-additive rate | Count eligible classification / count lines |
| Delivery lead time | Non-additive | SUM valid durations / COUNT valid durations |
| Ordered quantity | Conditionally additive | SUM scaled quantity / 100 |
| Received quantity | Conditionally additive | SUM scaled quantity / 100 |
| Unit cost | Non-additive | Quantity-weighted average when appropriate |
| Ageing bucket | Categorical | Group or filter |


## 10. Join fan-out prevention

- Maintain separate analytical facts at their original grain.
- Aggregate child records before joining to parent records.
- Do not sum repeated header amounts after one-to-many joins.
- Do not use SUM(DISTINCT amount) as a general solution
  because different transactions may have equal amounts.
- Validate record counts and monetary totals after joins.

## 11. Excel and Power BI implementation

Use integer minor-unit columns for additive monetary measures.

Divide by 100 only when constructing presentation measures.

Calculate ratios from the original additive numerators
and denominators.

Use blank values for undefined ratios rather than
automatically replacing them with zero.

Do not sum balances across reporting cutoffs.

## 12. KPI continuity

The provisional procurement metric identifiers differ
from the original enterprise KPI register.

The original identifiers must be preserved until a formal
mapping review has been completed.

Average purchase order value is a supplementary measure.

Purchase commitments are not an approved substitute for
recognised procurement expenditure.

Requisition-to-order cycle time is not equivalent to
supplier delivery lead time.

## 13. Governance restrictions

- Business metric approval remains outstanding.
- Enterprise reporting currency remains unconfirmed.
- Financial integration remains unapproved.
- Original enterprise KPI mapping remains unapproved.
- No procurement KPI has received business certification.
- Source records and production SQL definitions are unchanged.

## 14. Validation evidence

Refer to the numbered procurement precision validation
reports and the technical validation certificate associated
with this execution run.
