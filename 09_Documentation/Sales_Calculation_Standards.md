# Sales Calculation Standards

Enterprise Business Health Intelligence

## 1. Certification status

- Validation run: 20261210_220222_211006
- Technical status: PASSED - SALES PRECISION AND AGGREGATION VALIDATED
- Business metric approval: Not completed
- Reporting currency: Unconfirmed

## 2. Monetary precision

Monetary calculations use exact Decimal validation and integer minor-unit aggregation.

Aggregate integer amounts before dividing by 100 for presentation.

The two-decimal storage scale does not establish enterprise reporting currency.

## 3. Analytical calculation standards

| KPI | Measure | Formula | Status |
|---|---|---|---|
| SAL01 | Recorded sales order value | SUM(OrderTotalMinor) / 100 | Provisional |
| SAL02 | Total recorded orders | DISTINCTCOUNT(SalesOrderID) | Provisional |
| SAL03 | Average order value | SUM(OrderTotalMinor) / (100 * DISTINCTCOUNT(SalesOrderID)) | Provisional |
| SAL04 | Sales order value growth | (Current - Prior) / Prior * 100 | Provisional |
| SAL05 | Observed purchasing customers | DISTINCTCOUNT(CustomerID) | Provisional |
| SAL06 | Repeat purchase rate | Customers with >= 2 orders / observed purchasing customers * 100 | Provisional |
| SAL07 | Customer retention rate | Intersection of prior and current customers / prior customers * 100 | Provisional |
| SAL08 | Customer sales concentration | Customer order value / total order value * 100 | Provisional order-value proxy |
| SAL09 | Quantity return rate | Returned quantity / shipped quantity * 100 | Provisional |
| SAL10 | Discount rate | Not approved | Deferred |
| SAL11 | Quantity fulfilment rate | SUM(capped shipped quantity) / SUM(ordered quantity) * 100 | Provisional |
| SAL12 | Service billing revenue | SUM(LineAmountMinor) / 100 | Deferred recognised-revenue interpretation |

## 4. Aggregation policies

- Aggregate transaction headers once.
- Preaggregate child records before joining.
- Recalculate ratios from their components.
- Do not sum distinct customer counts across periods.
- Do not average monthly average order values.
- Keep incompatible item quantities separate.
- Separate commercial invoicing from recognised revenue.
- Do not double count service billing.
- Preserve recorded commission adjustment signs.

## 5. Excel implementation

Use integer minor-unit columns for monetary aggregation where supported.

Excel numeric precision is limited to 15 significant digits. Validate exported integer magnitudes before aggregation.

## 6. Power BI implementation

Use Whole Number columns for certified minor-unit values within supported limits.

Divide aggregated amounts by 100 in measures.

Validate data types, relationships, filters and totals before dashboard certification.

## 7. Outstanding review requirements

- **Financial integration:** Document linkage does not establish recognised revenue or account-level posting equivalence. The previously identified invoice-ledger difference of 621267.34 remains unresolved.
- **Commission adjustments:** Previously identified ledger sign reversal requires account-level business approval.
- **Reporting currency:** Enterprise-wide reporting currency has not been confirmed.
- **Transaction eligibility:** Order, invoice and return status eligibility remains unapproved.
- **Pricing:** 166 previously identified pricing formula differences remain under review.
- **Customer classifications:** Current customer master classifications may not represent historical classifications.
- **Active customers:** Observed purchasing customers must not be confused with active master records.
- **Customer retention:** Annual retention is an observed-order cohort measure, not contractual retention.
- **Period completeness:** Twelve observed months do not prove that a reporting year is complete.
- **Average order value:** Averages must be recalculated from total order value and total order count.
- **Unit of measure:** Quantities must not be aggregated across incompatible items or units.
- **Fulfilment:** Quantity fulfilment is not equivalent to on-time delivery.
- **Returns:** Shipment cohort and return cutoff require business approval.
- **Refunds:** Credit less cash refund is not necessarily an outstanding customer liability.
- **Service billing:** Service billing overlaps with commercial invoice reporting.
- **Service contribution:** Billing less recorded labour cost does not represent complete service profitability.
- **Commission allocation:** Payment allocation and posting signs require final business review.
- **Nonadditive monetary fields:** Credit limits, unit prices and hourly rates must not be interpreted as additive revenue.
- **Application validation:** Excel and Power BI calculations require separate application-level testing.
- **KPI certification:** Technical calculation validation does not constitute business KPI approval.