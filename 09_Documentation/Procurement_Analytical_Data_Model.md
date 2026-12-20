# Procurement Analytical Data Model

## Document control

| Attribute | Value |
|---|---|
| Project | Enterprise Business Health Intelligence |
| Department | Procurement and Accounts Payable |
| Stage | 4.7.4.5 |
| Version | 1.0 |
| Dataset preparation run | 20261211_061704_081950 |
| Previous precision run | 20261211_061022_680822 |
| Reporting cutoff | 2027-02-23 |
| Reporting currency | Unconfirmed |
| Business approval | Outstanding |

## 1. Purpose

This model provides technically validated procurement datasets for departmental exploratory analysis, Excel, Power BI, SQL reporting and predictive analytics.

The datasets preserve the certified production SQL analytical layer without changing source records.

## 2. Dataset inventory

| Dataset | Category | Grain | Records | Columns |
|---|---|---|---:|---:|
| Dim_Supplier.csv | Dimension | One record per supplier | 110 | 12 |
| Fact_Purchase_Requisition.csv | Transaction fact | One record per purchase requisition | 25,364 | 15 |
| Fact_Requisition_Conversion.csv | Derived fact | One record per purchase requisition | 25,364 | 21 |
| Fact_Purchase_Order.csv | Transaction fact | One record per purchase order | 18,832 | 18 |
| Fact_Purchase_Order_Line.csv | Transaction fact | One record per purchase order line | 24,842 | 19 |
| Fact_Goods_Receipt.csv | Transaction fact | One record per goods receipt | 27,683 | 14 |
| Fact_Goods_Receipt_Line.csv | Transaction fact | One record per goods receipt line | 29,597 | 19 |
| Fact_Order_Fulfilment.csv | Derived fact | One record per purchase order line | 24,842 | 19 |
| Fact_Delivery_Performance.csv | Derived fact | One record per purchase order | 18,832 | 13 |
| Fact_Purchase_Invoice.csv | Transaction fact | One record per purchase invoice | 40,204 | 21 |
| Fact_Purchase_Invoice_Line.csv | Transaction fact | One record per purchase invoice line | 40,648 | 22 |
| Fact_Three_Way_Matching.csv | Derived fact | One record per purchase invoice line | 40,648 | 29 |
| Fact_Purchase_Price_Variance.csv | Derived fact | One record per purchase invoice line | 40,648 | 15 |
| Fact_Disbursement_Payment.csv | Transaction fact | One record per disbursement payment | 40,127 | 22 |
| Fact_Invoice_Balance.csv | Snapshot fact | One record per invoice at fixed reporting cutoff | 40,204 | 19 |
| Summary_Payables_Ageing.csv | Aggregate snapshot | One record per cutoff and ageing bucket | 6 | 9 |
| Summary_Supplier_Performance.csv | Aggregate fact | One record per supplier across observed history | 110 | 24 |
| Summary_Monthly_Order_Performance.csv | Periodic aggregate | One record per observed order month | 36 | 8 |
| Summary_Monthly_Invoice_Performance.csv | Periodic aggregate | One record per observed invoice month | 36 | 8 |
| Summary_Monthly_Payment_Performance.csv | Periodic aggregate | One record per observed payment month | 37 | 7 |

## 3. Analytical model design

The procurement model is a multi-fact analytical architecture rather than a single flattened table.

- Supplier is a reusable analytical dimension.
- Requisition, order, receipt, invoice and payment datasets retain their original transaction grain.
- Derived facts preserve the grain of their corresponding transaction entities.
- Invoice balances represent a fixed reporting snapshot.
- Monthly and supplier summaries are preaggregated outputs.
- Summary tables must not be appended to transaction facts.

## 4. Validated relationship register

| Parent dataset | Child dataset | Key | Cardinality |
|---|---|---|---|
| Dim_Supplier.csv | Fact_Purchase_Order.csv | SupplierID | One-to-many |
| Dim_Supplier.csv | Fact_Purchase_Invoice.csv | SupplierID | One-to-many |
| Dim_Supplier.csv | Fact_Disbursement_Payment.csv | SupplierID | One-to-many |
| Fact_Purchase_Requisition.csv | Fact_Requisition_Conversion.csv | RequisitionID | One-to-one |
| Fact_Purchase_Requisition.csv | Fact_Purchase_Order_Line.csv | RequisitionID | One-to-one |
| Fact_Purchase_Order.csv | Fact_Purchase_Order_Line.csv | PurchaseOrderID | One-to-many |
| Fact_Purchase_Order.csv | Fact_Goods_Receipt.csv | PurchaseOrderID | One-to-many |
| Fact_Goods_Receipt.csv | Fact_Goods_Receipt_Line.csv | GoodsReceiptID | One-to-many |
| Fact_Purchase_Order_Line.csv | Fact_Goods_Receipt_Line.csv | POLineID | One-to-many |
| Fact_Purchase_Order_Line.csv | Fact_Order_Fulfilment.csv | POLineID | One-to-one |
| Fact_Purchase_Order.csv | Fact_Delivery_Performance.csv | PurchaseOrderID | One-to-one |
| Fact_Purchase_Order.csv | Fact_Purchase_Invoice.csv | PurchaseOrderID | One-to-many |
| Fact_Purchase_Invoice.csv | Fact_Purchase_Invoice_Line.csv | PurchaseInvoiceID | One-to-many |
| Fact_Purchase_Order_Line.csv | Fact_Purchase_Invoice_Line.csv | POLineID | One-to-many |
| Fact_Purchase_Invoice_Line.csv | Fact_Three_Way_Matching.csv | PILineID | One-to-one |
| Fact_Purchase_Invoice_Line.csv | Fact_Purchase_Price_Variance.csv | PILineID | One-to-one |
| Fact_Purchase_Invoice.csv | Fact_Disbursement_Payment.csv | PurchaseInvoiceID | One-to-many |
| Fact_Purchase_Invoice.csv | Fact_Invoice_Balance.csv | PurchaseInvoiceID | One-to-one |
| Dim_Supplier.csv | Summary_Supplier_Performance.csv | SupplierID | One-to-one |

These relationships are technically assessed candidates. They are not automatically activated in Power BI.

Use a conformed dimensional model with controlled filter propagation. Avoid multiple active paths between the same analytical entities.

## 5. Monetary representation

- Import validated minor-unit columns as whole numbers.
- Divide monetary minor units by 100 for presentation.
- Preserve integer values during aggregation.
- Do not sum unit costs or unweighted averages.
- Do not assign an enterprise reporting currency.

## 6. Quantity representation

- Scaled quantity fields use a multiplier of 100.
- Aggregate only compatible item and UOM groups.
- Mixed-item totals are technical diagnostics only.

## 7. Aggregation standards

| Measure | Classification | Method |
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

## 8. Power BI import guidance

1. Import the required CSV datasets using Power Query.
2. Replace the exact null token `\N` with null.
3. Apply column types from the analytical data dictionary.
4. Preserve identifiers as text where documented.
5. Use whole-number types for integer monetary fields.
6. Establish role-appropriate date dimensions.
7. Validate relationship paths before activation.
8. Calculate ratios from numerators and denominators.
9. Do not sum repeated header amounts at line grain.

## 9. Python import guidance

```python
import pandas as pd

df = pd.read_csv(
    "Fact_Purchase_Order.csv",
    dtype="string",
    keep_default_na=False,
    na_values=[r"\N"]
)

df["OrderTotalMinor"] = (
    df["OrderTotalMinor"].astype("Int64")
)
```

Apply the documented data types to other columns after import.

## 10. Excel import guidance

Import through Power Query rather than opening CSVs directly. Preserve identifier formats, explicit nulls and validated integer monetary fields.

Excel numeric precision is limited to 15 significant digits. Review numeric fields before converting large integers to Excel worksheet numbers.

## 11. Predictive analytics restrictions

Use event-date transaction datasets for chronological training and evaluation.

Do not use information that becomes available after the prediction date.

Full-history supplier performance summaries and fixed-cutoff balances must not be used as historical features without time-aware reconstruction.

## 12. KPI continuity

The original enterprise KPI register is preserved. Provisional procurement identifiers remain subject to business mapping approval.

Average purchase order value is supplementary.

Purchase commitments are not recognised expenditure. Invoice balances are not certified general-ledger AP.

## 13. Governance

- Business metric approval remains outstanding.
- Enterprise reporting currency remains unconfirmed.
- Financial integration remains unapproved.
- Original enterprise KPI mapping remains unapproved.
- No new database foreign keys have been created.
- No procurement KPI has received business certification.

## 14. Validation evidence

Refer to the Script 28 dataset inventory, dictionary, cell reconciliation, relationship register and technical certificate.