# Manufacturing and Production Metric Definitions

## Technical assessment information

- Run ID: 20261211_071051_530555
- Stage: 4.7.5.2
- Script: 31
- Version: 1.0
- Business approval: Pending
- Reporting currency: Unconfirmed

## Analytical methodology

Manufacturing measures are calculated at their native analytical grain before aggregation.

Production completion, material issues, labour entries, operation schedules and work order close records are assessed separately to prevent join fanout.

Monetary calculations use Python Decimal arithmetic. Minor-unit conversion is diagnostic until calculation standards are approved.

## Manufacturing benchmarks

| Measure | Result |
|---|---|
| Previous_Assessment_Run_ID | 20261211_070543_154907 |
| Manufacturing_Source_Tables | 15 |
| Manufacturing_Source_Records | 329249 |
| Monetary_Attributes_Assessed | 13 |
| Monetary_Values_Assessed | 359594 |
| Monetary_Conversion_Differences | 0 |
| Work_Orders | 13668 |
| Fully_Produced_Orders | 13083 |
| Partially_Produced_Orders | 27 |
| Orders_With_No_Completion | 558 |
| Production_Item_Mismatches | 0 |
| Completion_Cost_Component_Differences | 0 |
| Work_Orders_Meeting_Planned_Quantity_Pct | 95.719930 |
| Schedule_Eligible_Orders | 13082 |
| On_Time_Completed_Orders | 4614 |
| Late_Completed_Orders | 8468 |
| On_Time_Production_Completion_Pct | 35.269836 |
| Average_Production_Cycle_Days | 28.066580 |
| Negative_Production_Cycles | 1 |
| Recorded_Regular_Hours | 280013.66 |
| Recorded_Overtime_Hours | 47171.64 |
| Recorded_Labor_Cost | 9176404.49 |
| Labor_Entries_With_Missing_Hours | 0 |
| Overtime_Share_Pct | 14.417408 |
| Labor_Operation_Order_Inconsistencies | 0 |
| Capacity_Eligible_Centre_Days | 5900 |
| Overloaded_Work_Centre_Days | 6 |
| Unmatched_Schedule_Days | 0 |
| Duplicate_Calendar_Days | 0 |
| Eligible_Available_Capacity_Hours | 415760.74 |
| Eligible_Scheduled_Load_Hours | 234769.69 |
| Scheduled_Capacity_Load_Pct | 56.467499 |
| Capacity_Overload_Day_Pct | 0.101695 |
| Production_Operations | 50969 |
| Schedule_Eligible_Operations | 48933 |
| On_Time_Operations | 5481 |
| On_Time_Operation_Pct | 11.201030 |
| Material_Issue_Lines | 70126 |
| Recorded_Material_Issue_Cost | 30727191.33 |
| Missing_Material_BOM_Links | 0 |
| Material_BOM_Mismatches | 0 |
| Material_Component_Mismatches | 0 |
| Production_Completion_Material_Cost | 30340891.87 |
| Production_Completion_Direct_Labor_Cost | 5826152.11 |
| Production_Completion_Variable_Overhead_Cost | 2215311.66 |
| Production_Completion_Fixed_Overhead_Cost | 1716957.39 |
| Production_Completion_Recorded_Total_Cost | 40099313.03 |
| Work_Order_Close_Records | 12998 |
| Distinct_Orders_With_Close_Records | 12998 |
| Orders_With_Multiple_Close_Records | 0 |
| Recorded_Total_Manufacturing_Variance | 5424638.52 |
| Conversion_Variance_Equation_Differences | 0 |
| Total_Variance_Equation_Differences | 0 |
| Production_Items_Assessed | 83 |
| Candidate_Metric_Definitions | 10 |
| Provisional_Metric_Definitions | 8 |
| Deferred_Metric_Definitions | 2 |
| Manufacturing_KPIs_Certified | 0 |
| Databases_Preserved | 4 |
| Input_Evidence_Files_Verified | 205 |

## Candidate metric definitions

| Candidate ID | Metric | Status |
|---|---|---|
| MFG-CAND-01 | Work Orders Meeting Planned Quantity | PROVISIONAL |
| MFG-CAND-02 | Production Quantity Attainment | PROVISIONAL |
| MFG-CAND-03 | On-Time Production Completion | PROVISIONAL |
| MFG-CAND-04 | Average Production Cycle Time | PROVISIONAL |
| MFG-CAND-05 | Scheduled Capacity Loading | PROVISIONAL |
| MFG-CAND-06 | Overtime Share | PROVISIONAL |
| MFG-CAND-07 | Material Consumption Efficiency | DEFERRED |
| MFG-CAND-08 | Recorded Standard Production Cost | PROVISIONAL |
| MFG-CAND-09 | Recorded Manufacturing Cost Variance | PROVISIONAL |
| MFG-CAND-10 | Labour Efficiency | DEFERRED |

## Governance and limitations

- **Status governance:** Source status meanings require business confirmation. Recorded dates and quantities are used as separate diagnostic evidence; no status is silently excluded.
- **Production quantity aggregation:** Production quantities must be aggregated by compatible item and unit of measure. 
- **Production date sequence:** Completion date precedes release date. 1
- **Labour cost methodology:** Recorded extended labour cost is preserved. Overtime multipliers and payroll reconciliation require independent business confirmation. 
- **Capacity interpretation:** Scheduled hours divided by available hours measures planned capacity loading, not actual machine utilization. 
- **Labour efficiency:** Planned work centre load and recorded employee labour hours are not assumed to represent equivalent resources. 
- **BOM calculation methodology:** Standard material consumption requires confirmation of batch quantity, QuantityPerUnit semantics, scrap factor scale, effective BOM version and issue status. 
- **Material efficiency:** Material issue quantity is not automatically equivalent to actual consumed quantity or production scrap. 
- **Manufacturing cost interpretation:** Standard production completion costs, material issues and recorded labour costs represent different process measures and must not be added as enterprise expenses. 
- **Manufacturing variance governance:** Positive and negative recorded variances are not classified as favourable or unfavourable until the source sign convention is confirmed. 
- **Enterprise KPI continuity:** Candidate IDs are deliberately separate from original enterprise MFG KPI identifiers. Original definitions must be mapped and reconciled before implementation. 
- **Unsupported manufacturing measures:** OEE, first-pass yield, defect rate, machine downtime and actual machine utilization are not certified from the available manufacturing evidence. 
- **Reporting currency:** Monetary values remain in unconfirmed source units. 
- **Financial integration:** Manufacturing cost measures require ledger reconciliation before integration with financial statements. 

## Certification boundary

This stage establishes technical diagnostic benchmarks. It does not approve manufacturing KPIs, reporting currency, financial integration or business targets.

No production database, source data or SQL view has been modified.