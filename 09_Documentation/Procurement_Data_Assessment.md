# Procurement and Accounts Payable Data Assessment

**Project:** Enterprise Business Health Intelligence
**Stage:** 4.7.4.1
**Run ID:** 20261211_042204_741025

## 1. Assessment purpose

Establish the technical foundation for procurement and accounts payable analytical modelling.

## 2. Source table inventory

| Table | Records | Attributes | Missing cells |
|---|---:|---:|---:|
| Supplier | 110 | 17 | 0 |
| PurchaseRequisition | 25,364 | 13 | 21,458 |
| PurchaseOrder | 18,832 | 10 | 4,408 |
| PurchaseOrderLine | 24,842 | 8 | 0 |
| GoodsReceipt | 27,683 | 7 | 0 |
| GoodsReceiptLine | 29,597 | 7 | 0 |
| PurchaseInvoice | 40,204 | 13 | 355 |
| PurchaseInvoiceLine | 40,648 | 10 | 41,003 |
| DisbursementPayment | 40,127 | 10 | 27,997 |

## 3. Technical assessment

- Procurement tables assessed: 9
- Attributes assessed: 95
- Primary keys assessed: 9
- Relationships assessed: 15
- Cross-department integrations: 3
- Numerical attributes: 16
- Temporal attributes: 11

## 4. Candidate procurement KPIs

| KPI | Name | Preliminary status |
|---|---|---|
| PRC01 | Total procurement expenditure | CANDIDATE FIELDS IDENTIFIED |
| PRC02 | Purchase order volume | CANDIDATE FIELDS IDENTIFIED |
| PRC03 | Supplier on-time delivery rate | ADDITIONAL FIELD REVIEW REQUIRED |
| PRC04 | Purchase order fulfilment rate | CANDIDATE FIELDS IDENTIFIED |
| PRC05 | Average procurement lead time | CANDIDATE FIELDS IDENTIFIED |
| PRC06 | Supplier concentration | CANDIDATE FIELDS IDENTIFIED |
| PRC07 | Purchase price variance | CANDIDATE FIELDS IDENTIFIED |
| PRC08 | Outstanding accounts payable | CANDIDATE FIELDS IDENTIFIED |
| PRC09 | Supplier on-time payment rate | CANDIDATE FIELDS IDENTIFIED |

## 5. Outstanding governance requirements

No procurement KPI is business approved or certified.
Monetary profiling totals are diagnostic only.
Enterprise reporting currency remains unconfirmed.
Three-way matching and financial integration require subsequent validation.

## 6. Next stage

Stage 4.7.4.2 — Procurement Metric Definition.
