# Manufacturing SQL Implementation Contract

## Technical information

- Run ID: 20261211_182906_649846
- Stage: 4.7.5.3
- Script: 32
- Version: 1.0
- Database modifications: None
- Business approval: Pending

## Independent validation benchmarks

| Benchmark | Result |
|---|---|
| Previous_Assessment_Run_ID | 20261211_070543_154907 |
| Previous_Metric_Definition_Run_ID | 20261211_071051_530555 |
| Enterprise_Tables | 85 |
| Enterprise_Records | 2270230 |
| Enterprise_Attributes | 922 |
| Enterprise_Primary_Keys | 82 |
| Enterprise_Foreign_Keys | 98 |
| Existing_SQL_Views | 48 |
| Manufacturing_Tables | 15 |
| Manufacturing_Records | 329249 |
| Monetary_Fields_Validated | 13 |
| Monetary_Values_Validated | 359594 |
| Monetary_Conversion_Mismatches | 0 |
| Script_30_Monetary_Values | 308087 |
| Script_31_Monetary_Values | 359594 |
| Monetary_Coverage_Difference | 51507 |
| Historical_Monetary_Fields_Resolved | 13 |
| Historical_Monetary_Coverage_Reconciled | True |
| Declared_Manufacturing_Relationships | 20 |
| Undeclared_Relationships_Assessed | 22 |
| Relationship_Observations | 1186454 |
| Declared_Relationship_Orphans | 0 |
| Relationships_With_Fanout_Risk | 37 |
| Structural_Consistency_Checks | 8 |
| Structural_Consistency_Mismatches | 0 |
| Schedule_Horizon_Start | 2024-01-01 |
| Schedule_Horizon_End | 2027-01-15 |
| Activity_Horizon_Available_Hours | 391156.19 |
| Activity_Horizon_Scheduled_Hours | 234769.69 |
| Activity_Horizon_Capacity_Load_Pct | 60.019423 |
| Completion_Conversion_Cost_Differences | 0 |
| Incomplete_Completion_Cost_Components | 0 |
| Work_Orders | 13668 |
| Fully_Produced_Orders | 13083 |
| Partially_Produced_Orders | 27 |
| Orders_With_No_Completion | 558 |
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
| Production_Completion_Material_Cost | 30340891.87 |
| Production_Completion_Direct_Labor_Cost | 5826152.11 |
| Production_Completion_Variable_Overhead_Cost | 2215311.66 |
| Production_Completion_Fixed_Overhead_Cost | 1716957.39 |
| Production_Completion_Recorded_Total_Cost | 40099313.03 |
| Completion_Cost_Component_Differences | 0 |
| Work_Order_Close_Records | 12998 |
| Distinct_Orders_With_Close_Records | 12998 |
| Orders_With_Multiple_Close_Records | 0 |
| Recorded_Total_Manufacturing_Variance | 5424638.52 |
| Conversion_Variance_Equation_Differences | 0 |
| Total_Variance_Equation_Differences | 0 |
| Independent_Benchmarks_Assessed | 42 |
| Independent_Benchmarks_Passed | 42 |
| Fanout_Scenarios_Assessed | 8 |
| Unsafe_Raw_Join_Scenarios | 8 |
| Safe_Work_Order_Aggregation_Rows | 13668 |
| Unassigned_Labor_Entries | 17742 |
| Original_Manufacturing_KPIs_Recovered | 10 |
| Candidate_Manufacturing_Metrics | 10 |
| Provisional_Manufacturing_Metrics | 8 |
| Deferred_Manufacturing_Metrics | 2 |
| Manufacturing_KPIs_Certified | 0 |
| BOM_Headers_Assessed | 83 |
| BOM_Components_Assessed | 300 |
| BOM_Components_With_Positive_Batch | 300 |
| BOM_Scrap_Values_Within_Zero_One | 300 |
| Ledger_Candidate_Columns_Assessed | 5 |
| Ledger_Linkage_Candidates | 34 |
| Proposed_Manufacturing_SQL_Views | 24 |
| Proposed_View_Dependencies | 40 |
| Expected_Manufacturing_View_Rows | 444252 |
| Expected_Enterprise_SQL_Views | 72 |
| Manufacturing_Aggregation_Standards | 28 |
| Databases_Preserved | 4 |
| Historical_Evidence_Files_Verified | 229 |
| Ready_For_Development_Database_Setup | True |
| Unrestricted_SQL_Implementation_Approved | False |
| Historical_Coverage_Review_Required | False |
| Original_KPI_Register_Review_Required | False |

## Proposed analytical views

| Order | View | Grain | Expected rows |
|---|---|---|---:|
| 1 | vw_mfg_work_center | Work centre | 5 |
| 2 | vw_mfg_bom_header | BOM version | 83 |
| 3 | vw_mfg_bom_component | BOM component line | 300 |
| 4 | vw_mfg_routing | Routing version | 83 |
| 5 | vw_mfg_routing_operation | Routing operation | 310 |
| 6 | vw_mfg_work_order | Work order | 13668 |
| 7 | vw_mfg_completion_header | Production completion event | 17352 |
| 8 | vw_mfg_completion_line | Production completion line | 17352 |
| 9 | vw_mfg_production_attainment | Work order | 13668 |
| 10 | vw_mfg_schedule_performance | Work order | 13668 |
| 11 | vw_mfg_labor_entry | Labour entry | 68859 |
| 12 | vw_mfg_labor_order | Assigned work order | 13023 |
| 13 | vw_mfg_operation | Work order operation | 50969 |
| 14 | vw_mfg_operation_schedule | Operation schedule record | 52004 |
| 15 | vw_mfg_daily_capacity | Work centre and calendar date | 5900 |
| 16 | vw_mfg_material_issue_header | Material issue event | 19240 |
| 17 | vw_mfg_material_issue_line | Material issue line | 70126 |
| 18 | vw_mfg_material_component | Work order, component and BOM line | 47854 |
| 19 | vw_mfg_work_order_close | Work order close record | 12998 |
| 20 | vw_mfg_standard_cost | Work order | 13668 |
| 21 | vw_mfg_cost_variance | Work order close record | 12998 |
| 22 | vw_mfg_item_performance | Production item | 83 |
| 23 | vw_mfg_monthly_performance | Calendar year and month | 36 |
| 24 | vw_mfg_work_center_performance | Work centre | 5 |

## Required implementation controls

- Create a separate manufacturing development database.
- Preserve all previously certified analytical views.
- Do not modify source tables.
- Do not create inferred database foreign keys.
- Preserve native transaction grains.
- Use independently validated scaled integers.
- Reconcile all historical manufacturing benchmarks.
- Validate every output key and analytical dependency.
- Publish only after independent validation.

## Outstanding governance reviews

- **Undeclared relationship:** Candidate requires further validation. WorkOrderOperation -> LaborTimeEntry; Orphans=51114
- **Production date sequence:** Invalid production cycles excluded from the cycle-time benchmark. 1
- **KPI mapping:** Original and candidate metric identifiers remain separate until formula-level continuity is approved. 
- **BOM methodology:** Observed numeric ranges do not establish the intended scrap factor scale or standard consumption formula. 
- **Manufacturing financial integration:** Ledger source labels are exploratory evidence. No accounting linkage or expense reconciliation is approved by this assessment. 
- **Business governance:** Status eligibility, currency, variance signs, BOM semantics and financial integration remain subject to approval. 
- **Manufacturing view contract:** View specifications are proposed. Exact output columns, nullable keys and SQL expressions must be validated in the implementation preflight. 

## Certification boundary

This contract supports controlled development setup and implementation preflight. It does not certify manufacturing KPIs or authorize production promotion.

No source data or existing SQL view has been modified.