# Sales Analytical Data Model

## Enterprise Business Health Intelligence

Stage 4.7.3.5 — Sales Analytical Dataset Preparation

Technical run: `20261211_040122_060465`

Previous precision run: `20261210_220222_211006`

## 1. Model purpose

The model supports commercial performance analysis, customer behaviour assessment, order fulfilment, returns, service activity and commission analysis.

## 2. Dataset inventory

| Dataset | Type | Grain | Records |
|---|---|---|---:|
| `sales_dim_customer` | Dimension | One customer | 220 |
| `sales_dim_item` | Dimension | One enterprise item | 266 |
| `sales_dim_employee` | Dimension | One employee; restricted analytical attributes | 120 |
| `sales_fact_order_header` | Fact | One recorded sales order | 5,819 |
| `sales_fact_order_line` | Fact | One recorded sales order line | 22,269 |
| `sales_fact_invoice_header` | Fact | One recorded sales invoice | 20,914 |
| `sales_fact_invoice_line` | Fact | One recorded sales invoice line | 27,933 |
| `sales_fact_shipment_line` | Fact | One shipment line | 27,503 |
| `sales_fact_order_fulfilment` | Fact | One order line with shipment summary | 22,269 |
| `sales_fact_return_line` | Fact | One recorded return line | 637 |
| `sales_fact_shipment_return_summary` | Fact | One shipment line with return summary | 27,503 |
| `sales_fact_credit_memo` | Fact | One recorded credit memo | 612 |
| `sales_fact_customer_refund` | Fact | One recorded customer refund | 222 |
| `sales_fact_service_billing` | Fact | One service billing line | 439 |
| `sales_fact_service_time` | Fact | One service time entry | 2,872 |
| `sales_fact_service_engagement` | Fact | One service engagement summary | 239 |
| `sales_fact_commission_accrual` | Fact | One commission accrual | 27,933 |
| `sales_fact_commission_adjustment` | Fact | One commission adjustment | 637 |
| `sales_fact_commission_payment` | Fact | One commission payment | 196 |
| `sales_fact_customer_monthly_activity` | Fact | One customer per observed order month | 3,868 |
| `sales_fact_monthly_order_performance` | Fact | One observed order reporting month | 36 |
| `sales_fact_monthly_invoice_performance` | Fact | One observed invoice reporting month | 36 |
| `sales_dim_date` | Dimension | One calendar date | 1,461 |
| `sales_dim_reporting_period` | Dimension | One observed sales reporting month | 36 |

## 3. Dimensional modelling standards

- Use single-direction dimension-to-fact filters.
- Keep transaction identifiers as text.
- Do not automatically create fact-to-fact relationships.
- Preserve separate transaction and summary grains.
- Use role-playing dates or inactive date relationships.
- Avoid activating multiple date paths simultaneously.
- Use reporting-period dimensions for monthly summaries.
- Review all proposed relationships before activation.

## 4. Relationship inventory

| Parent | Child | Child key | Active proposed | Orphans |
|---|---|---|---|---:|
| `sales_dim_customer` | `sales_fact_order_header` | `CustomerID` | True | 0 |
| `sales_dim_employee` | `sales_fact_order_header` | `SalesRepEmployeeID` | True | 0 |
| `sales_dim_date` | `sales_fact_order_header` | `OrderDate` | True | 0 |
| `sales_dim_date` | `sales_fact_order_header` | `RequestedDeliveryDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_order_header` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_order_line` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_order_line` | `ItemID` | True | 0 |
| `sales_dim_employee` | `sales_fact_order_line` | `SalesRepEmployeeID` | True | 0 |
| `sales_dim_date` | `sales_fact_order_line` | `OrderDate` | True | 0 |
| `sales_dim_date` | `sales_fact_order_line` | `RequestedDeliveryDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_order_line` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_invoice_header` | `CustomerID` | True | 0 |
| `sales_dim_date` | `sales_fact_invoice_header` | `InvoiceDate` | True | 0 |
| `sales_dim_date` | `sales_fact_invoice_header` | `DueDate` | False | 0 |
| `sales_dim_date` | `sales_fact_invoice_header` | `PaymentDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_invoice_header` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_invoice_line` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_invoice_line` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_invoice_line` | `InvoiceDate` | True | 0 |
| `sales_dim_reporting_period` | `sales_fact_invoice_line` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_shipment_line` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_shipment_line` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_shipment_line` | `ShipmentDate` | True | 0 |
| `sales_dim_date` | `sales_fact_shipment_line` | `DeliveryDate` | False | 0 |
| `sales_dim_date` | `sales_fact_shipment_line` | `OrderDate` | False | 0 |
| `sales_dim_date` | `sales_fact_shipment_line` | `RequestedDeliveryDate` | False | 0 |
| `sales_dim_customer` | `sales_fact_order_fulfilment` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_order_fulfilment` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_order_fulfilment` | `OrderDate` | True | 0 |
| `sales_dim_date` | `sales_fact_order_fulfilment` | `RequestedDeliveryDate` | False | 0 |
| `sales_dim_date` | `sales_fact_order_fulfilment` | `FirstShipmentDate` | False | 0 |
| `sales_dim_date` | `sales_fact_order_fulfilment` | `LastShipmentDate` | False | 0 |
| `sales_dim_date` | `sales_fact_order_fulfilment` | `LastObservedDeliveryDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_order_fulfilment` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_return_line` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_return_line` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_return_line` | `ReturnDate` | True | 0 |
| `sales_dim_date` | `sales_fact_return_line` | `ShipmentDate` | False | 0 |
| `sales_dim_customer` | `sales_fact_shipment_return_summary` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_shipment_return_summary` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_shipment_return_summary` | `ShipmentDate` | True | 0 |
| `sales_dim_date` | `sales_fact_shipment_return_summary` | `DeliveryDate` | False | 0 |
| `sales_dim_date` | `sales_fact_shipment_return_summary` | `FirstReturnDate` | False | 0 |
| `sales_dim_date` | `sales_fact_shipment_return_summary` | `LastReturnDate` | False | 0 |
| `sales_dim_customer` | `sales_fact_credit_memo` | `CustomerID` | True | 0 |
| `sales_dim_employee` | `sales_fact_credit_memo` | `ApprovedByEmployeeID` | True | 0 |
| `sales_dim_date` | `sales_fact_credit_memo` | `CreditMemoDate` | True | 0 |
| `sales_dim_date` | `sales_fact_credit_memo` | `ApprovedDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_credit_memo` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_customer_refund` | `CustomerID` | True | 0 |
| `sales_dim_employee` | `sales_fact_customer_refund` | `ApprovedByEmployeeID` | True | 0 |
| `sales_dim_date` | `sales_fact_customer_refund` | `RefundDate` | True | 0 |
| `sales_dim_date` | `sales_fact_customer_refund` | `ClearedDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_customer_refund` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_service_billing` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_service_billing` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_service_billing` | `BillingPeriodStartDate` | True | 0 |
| `sales_dim_date` | `sales_fact_service_billing` | `BillingPeriodEndDate` | False | 0 |
| `sales_dim_customer` | `sales_fact_service_time` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_service_time` | `ItemID` | True | 0 |
| `sales_dim_employee` | `sales_fact_service_time` | `EmployeeID` | True | 0 |
| `sales_dim_employee` | `sales_fact_service_time` | `ApprovedByEmployeeID` | False | 0 |
| `sales_dim_date` | `sales_fact_service_time` | `WorkDate` | True | 0 |
| `sales_dim_date` | `sales_fact_service_time` | `ApprovedDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_service_time` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_service_engagement` | `CustomerID` | True | 0 |
| `sales_dim_item` | `sales_fact_service_engagement` | `ItemID` | True | 0 |
| `sales_dim_date` | `sales_fact_service_engagement` | `StartDate` | False | 0 |
| `sales_dim_date` | `sales_fact_service_engagement` | `EndDate` | False | 0 |
| `sales_dim_customer` | `sales_fact_commission_accrual` | `CustomerID` | True | 0 |
| `sales_dim_employee` | `sales_fact_commission_accrual` | `SalesRepEmployeeID` | True | 0 |
| `sales_dim_employee` | `sales_fact_commission_accrual` | `CreatedByEmployeeID` | False | 0 |
| `sales_dim_date` | `sales_fact_commission_accrual` | `AccrualDate` | True | 0 |
| `sales_dim_reporting_period` | `sales_fact_commission_accrual` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_commission_adjustment` | `CustomerID` | True | 0 |
| `sales_dim_employee` | `sales_fact_commission_adjustment` | `SalesRepEmployeeID` | True | 0 |
| `sales_dim_employee` | `sales_fact_commission_adjustment` | `ApprovedByEmployeeID` | False | 0 |
| `sales_dim_date` | `sales_fact_commission_adjustment` | `AdjustmentDate` | True | 0 |
| `sales_dim_date` | `sales_fact_commission_adjustment` | `ApprovedDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_commission_adjustment` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_employee` | `sales_fact_commission_payment` | `SalesRepEmployeeID` | True | 0 |
| `sales_dim_employee` | `sales_fact_commission_payment` | `ApprovedByEmployeeID` | False | 0 |
| `sales_dim_date` | `sales_fact_commission_payment` | `PaymentDate` | True | 0 |
| `sales_dim_date` | `sales_fact_commission_payment` | `PeriodStartDate` | False | 0 |
| `sales_dim_date` | `sales_fact_commission_payment` | `PeriodEndDate` | False | 0 |
| `sales_dim_date` | `sales_fact_commission_payment` | `ClearedDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_commission_payment` | `ReportingPeriodKey` | False | 0 |
| `sales_dim_customer` | `sales_fact_customer_monthly_activity` | `CustomerID` | True | 0 |
| `sales_dim_date` | `sales_fact_customer_monthly_activity` | `FirstObservedOrderDate` | False | 0 |
| `sales_dim_date` | `sales_fact_customer_monthly_activity` | `LastObservedOrderDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_customer_monthly_activity` | `ReportingPeriodKey` | True | 0 |
| `sales_dim_date` | `sales_fact_monthly_order_performance` | `FirstObservedOrderDate` | False | 0 |
| `sales_dim_date` | `sales_fact_monthly_order_performance` | `LastObservedOrderDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_monthly_order_performance` | `ReportingPeriodKey` | True | 0 |
| `sales_dim_date` | `sales_fact_monthly_invoice_performance` | `FirstObservedInvoiceDate` | False | 0 |
| `sales_dim_date` | `sales_fact_monthly_invoice_performance` | `LastObservedInvoiceDate` | False | 0 |
| `sales_dim_reporting_period` | `sales_fact_monthly_invoice_performance` | `ReportingPeriodKey` | True | 0 |

## 5. Monetary precision

Monetary columns ending in `Minor` are exported as exact integer minor-unit values.

The source scale is 100. Divide by 100 only when presenting approved monetary measures.

The enterprise reporting currency remains unconfirmed.

## 6. Aggregation restrictions

- Do not add order headers and order lines together.
- Do not add invoice headers and invoice lines together.
- Do not add monthly summaries to transaction totals.
- Recompute ratios and averages at the selected grain.
- Do not sum distinct customer counts across months.
- Aggregate quantities only within compatible units.
- Commercial invoice amounts are not recognised revenue.

## 7. Data governance

Customer contact information and unnecessary employee personal attributes are excluded using column rules.

The model retains customer organisation names and operational identifiers. Public release requires manual privacy review.

## 8. Business review limitations

- **Temporal semantics:** sales_fact_commission_accrual.CreatedDate not linked to the calendar dimension
- **Prior review exceptions:** 20 previous sales precision review exceptions remain subject to business assessment.
- **Reporting currency:** Enterprise reporting currency is unconfirmed.
- **Revenue recognition:** Recorded commercial invoices must not be treated as recognised accounting revenue.
- **Invoice-to-ledger reconciliation:** Previously identified invoice-to-ledger differences remain unresolved.
- **Commission adjustment signs:** Recorded adjustment signs are preserved. Accounting sign interpretation is unapproved.
- **Mixed units of measure:** Quantity measures must be aggregated within compatible item and unit-of-measure groups.
- **Transaction statuses:** Recorded transaction populations are retained. No new business status exclusions are authorised.
- **Customer retention:** Observed purchasing behaviour is not proof of contractual customer retention.
- **Service contribution:** Recorded billing less labour cost is a diagnostic contribution measure, not net profit.
- **Discount calculation:** Recorded line totals are retained. Discount reconstruction remains unapproved.
- **Reporting period completeness:** Calendar coverage does not establish business-period completeness.
- **Non-additive measures:** Ratios, averages, rates and distinct customer counts must be recomputed at the reporting grain.
- **Overlapping fact tables:** Headers, lines and summaries represent overlapping commercial transactions. Their totals must not be added together.
- **Power BI relationship implementation:** Relationships are proposed and technically checked but have not been implemented or tested inside Power BI.
- **Privacy and data minimisation:** Rule-based column exclusions are applied. A manual privacy review is required before public GitHub publication.
- **Business KPI certification:** No sales KPI has received final business approval.

## 9. Technical validation results

- Dimensions: 5
- Fact tables: 19
- Analytical records: 194,040
- Relationships validated: 97
- Relationship orphans: 0
- Controls passed: 720/720
- Critical exceptions: 0
- Review exceptions: 17
- Production database unchanged: True

## 10. Certification boundary

This document represents internal technical validation of the analytical dataset preparation process.

It does not represent final KPI approval, external financial certification, or completed Power BI testing.