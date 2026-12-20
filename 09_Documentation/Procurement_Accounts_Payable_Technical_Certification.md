# Procurement and Accounts Payable
## Final Technical Certification

| Document attribute | Value |
|---|---|
| Project | Enterprise Business Health Intelligence |
| Stage | 4.7.4.6 |
| Version | 1.0 |
| Certification run | 20261211_063753_705990 |
| Previous dataset preparation run | 20261211_061704_081950 |
| Certification date | 2026-12-11 |
| Technical status | PASSED |
| Business approval | Outstanding |

## 1. Executive certification statement

The Procurement and Accounts Payable SQL analytical layer has satisfied the defined technical certification requirements for source preservation, analytical views, dataset integrity, monetary precision, relationship integrity and evidence traceability.

This certification establishes technical readiness for subsequent departmental analytics and enterprise integration. It does not constitute an external audit, accounting assurance or business KPI approval.

## 2. Certification scope

- Nine procurement source tables.
- 247,407 procurement source records.
- 95 procurement source attributes.
- Twenty production analytical views.
- Twenty published analytical datasets.
- 438,170 analytical records.
- 334 analytical columns across datasets.
- 8,569,368 independently reconciled analytical cells.

## 3. Historical development evidence

| Certificate | Historical run | Status |
|---|---|---|
| 292_procurement_assessment_certificate.json | 20261211_042204_741025 | PASSED - PROCUREMENT DATA ASSESSMENT COMPLETED |
| 315_procurement_metric_definition_certificate.json | 20261211_043131_247404 | PASSED - PROCUREMENT METRIC DEFINITIONS ASSESSED |
| 339_procurement_sql_preimplementation_certificate.json | 20261211_044204_411738 | PASSED - PROCUREMENT SQL PREIMPLEMENTATION VALIDATED |
| 350_procurement_development_setup_certificate.json | 20261211_044747_677829 | PASSED - PROCUREMENT DEVELOPMENT DATABASE READY |
| 360_procurement_view_implementation_certificate.json | 20261211_050120_411526 | PASSED - PROCUREMENT VIEWS IMPLEMENTED |
| 382_procurement_independent_validation_certificate.json | 20261211_051421_471419 | PASSED - INDEPENDENT VALIDATION WITH DOCUMENTED REVIEW REQUIREMENTS |
| 392_procurement_traceability_certificate.json | 20261211_053046_954749 | PASSED - COMPLETE TECHNICAL TRACEABILITY |
| 406_procurement_production_promotion_certificate.json | 20261211_053511_500422 | PASSED - PROCUREMENT PRODUCTION PROMOTION COMPLETED |
| 428_procurement_precision_certificate.json | 20261211_061022_680822 | PASSED - PROCUREMENT PRECISION VALIDATED |
| 447_procurement_analytical_dataset_certificate.json | 20261211_061704_081950 | PASSED - PROCUREMENT ANALYTICAL DATASETS PREPARED |

## 4. Technical certification requirements

| Requirement | Status |
|---|---|
| Historical evidence chain | PASS |
| Database integrity | PASS |
| Enterprise source preservation | PASS |
| Procurement source preservation | PASS |
| Production analytical views | PASS |
| Existing finance and sales views | PASS |
| Published analytical datasets | PASS |
| Independent full cell reconciliation | PASS |
| Analytical primary key integrity | PASS |
| Analytical relationship integrity | PASS |
| Exact numeric reconciliation | PASS |
| Independent benchmark calculations | PASS |
| Aggregation standard preservation | PASS |
| KPI continuity | PASS |
| Historical review preservation | PASS |
| Governance restrictions documented | PASS |
| Database preservation | PASS |
| Published dataset preservation | PASS |

## 5. Published analytical datasets

| Dataset | Records | Columns | Cell mismatches |
|---|---:|---:|---:|
| Dim_Supplier.csv | 110 | 12 | 0 |
| Fact_Purchase_Requisition.csv | 25,364 | 15 | 0 |
| Fact_Requisition_Conversion.csv | 25,364 | 21 | 0 |
| Fact_Purchase_Order.csv | 18,832 | 18 | 0 |
| Fact_Purchase_Order_Line.csv | 24,842 | 19 | 0 |
| Fact_Goods_Receipt.csv | 27,683 | 14 | 0 |
| Fact_Goods_Receipt_Line.csv | 29,597 | 19 | 0 |
| Fact_Order_Fulfilment.csv | 24,842 | 19 | 0 |
| Fact_Delivery_Performance.csv | 18,832 | 13 | 0 |
| Fact_Purchase_Invoice.csv | 40,204 | 21 | 0 |
| Fact_Purchase_Invoice_Line.csv | 40,648 | 22 | 0 |
| Fact_Three_Way_Matching.csv | 40,648 | 29 | 0 |
| Fact_Purchase_Price_Variance.csv | 40,648 | 15 | 0 |
| Fact_Disbursement_Payment.csv | 40,127 | 22 | 0 |
| Fact_Invoice_Balance.csv | 40,204 | 19 | 0 |
| Summary_Payables_Ageing.csv | 6 | 9 | 0 |
| Summary_Supplier_Performance.csv | 110 | 24 | 0 |
| Summary_Monthly_Order_Performance.csv | 36 | 8 | 0 |
| Summary_Monthly_Invoice_Performance.csv | 36 | 8 | 0 |
| Summary_Monthly_Payment_Performance.csv | 37 | 7 | 0 |

## 6. Monetary precision and reconciliation

All 43 previously validated integer calculation fields have been independently reconciled.

- 39 monetary minor-unit fields.
- 3 scaled quantity fields.
- 1 intermediate calculation field.
- 1,005,908 populated numeric values.
- Zero numeric reconciliation failures.

## 7. Preliminary procurement diagnostic findings

| Measure | Recorded or derived value |
|---|---:|
| Purchase commitments | 53,954,145.52 |
| Recorded purchase invoices | 56,461,312.87 |
| Recorded payments | 51,951,544.50 |
| Outstanding invoice balance | 4,509,768.37 |
| Overdue invoice balance | 4,405,362.91 |
| Purchase price variance | 256,577.20 |
| On-time invoice settlement | 34.856679% |
| Overdue share of outstanding balance | 97.684904% |

The reporting currency remains unconfirmed. These amounts represent different transaction stages and must not be combined as a single expenditure measure.

The accounts payable balances are operational diagnostics at the fixed reporting cutoff, not certified general-ledger balances.

## 8. Analytical relationships

Nineteen analytical relationships were independently revalidated across 587,289 populated child-key observations.

No orphan records, duplicate analytical primary keys or null analytical primary keys were identified.

The relationship register does not constitute an activated Power BI semantic model.

## 9. KPI continuity

The original enterprise KPI identifiers PRC01-PRC09 remain preserved.

Nine provisional KPI calculations are retained, together with ten continuity records.

Zero procurement KPIs have received business certification.

## 10. Governance restrictions

| Governance topic | Status | Restriction |
|---|---|---|
| Enterprise reporting currency | UNCONFIRMED | Do not automatically label all monetary values USD. |
| Procurement-to-ledger integration | NOT APPROVED | Operational invoice balances are not certified ledger AP. |
| Original enterprise KPI mapping | PENDING | Preserve original PRC01-PRC09 definitions. |
| Business KPI certification | 0 OF 9 CERTIFIED | All procurement KPI calculations remain provisional. |
| Purchase order line formula differences | 86 RECORDED DIFFERENCES | Retain recorded source amounts. |
| Purchase invoice line formula differences | 144 RECORDED DIFFERENCES | Retain recorded source amounts. |
| Purchase price variance rounding | LINE-LEVEL ROUNDING REQUIRED | Do not substitute aggregate-level rounding. |
| Mixed-item quantities | RESTRICTED | Aggregate only compatible items and units of measure. |
| Undeclared source relationships | NOT ACTIVATED | Do not infer new database foreign keys. |
| Analytical relationship activation | PENDING | Validate Power BI filter paths before activation. |
| Accounts payable reporting cutoff | 2027-02-23 | Balances are fixed-cutoff diagnostic snapshots. |
| Excel application validation | NOT PERFORMED | Validate data types and calculations in Excel. |
| Power BI application validation | NOT PERFORMED | Validate DAX measures and semantic relationships. |
| Predictive analytics | NOT PERFORMED | Prevent future-information leakage. |
| Public portfolio disclosure | REVIEW REQUIRED | Confirm dataset redistribution rights and disclosure suitability. |
| Shared enterprise dimensions | INTEGRATION PENDING | Integrate Item, Employee, Warehouse and Date dimensions. |

## 11. Historical review preservation

Historical review records retained: 120.

Historical review records may contain recurring issues from multiple development stages. Their count does not represent the number of distinct unresolved business issues.

No historical review issue has been automatically treated as resolved or business-approved.

## 12. Database preservation

| Database | SHA256 | Unchanged |
|---|---|---|
| Production | `E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11` | Yes |
| Finance Development | `794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0` | Yes |
| Sales Development | `A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264` | Yes |
| Procurement Development | `E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11` | Yes |

## 13. Certification limitations

- The source is an educational business dataset.
- Technical certification is an internal project control.
- Enterprise reporting currency is unconfirmed.
- Financial integration is not approved.
- Excel application validation remains outstanding.
- Power BI application validation remains outstanding.
- Predictive models have not yet been developed.
- No business KPI certification has been granted.
- Historical certificate hashes establish consistency with the recorded evidence, not external authenticity.

## 14. Departmental completion

Stage 4.7.4 — Procurement and Accounts Payable: TECHNICALLY COMPLETED.

The project is ready to proceed to Stage 4.7.5 — Manufacturing and Production, subject to successful publication of this certification and its supporting evidence.

## 15. Certification evidence

Refer to the final certification register, validation controls, evidence verification register, consolidated historical review register and machine-readable technical certificate.