# Manufacturing and Production
## Source Data Assessment

| Document attribute | Value |
|---|---|
| Project | Enterprise Business Health Intelligence |
| Stage | 4.7.5.1 |
| Version | 1.1 |
| Assessment run | 20261211_070543_154907 |
| Assessment date | 2026-12-11 |
| Technical status | PASSED |
| Business metric approval | Pending |

## 1. Executive assessment

The manufacturing source assessment establishes the technical foundation for subsequent production performance analysis, manufacturing metric definition and SQL analytical modelling.

The source represents an educational enterprise dataset rather than verified internal company records.

## 2. Manufacturing source inventory

| Table | Records | Attributes | Primary key |
|---|---:|---:|---|
| BillOfMaterial | 83 | 7 | BOMID |
| BillOfMaterialLine | 300 | 6 | BOMLineID |
| LaborTimeEntry | 68,859 | 14 | LaborTimeEntryID |
| MaterialIssue | 19,240 | 7 | MaterialIssueID |
| MaterialIssueLine | 70,126 | 7 | MaterialIssueLineID |
| ProductionCompletion | 17,352 | 7 | ProductionCompletionID |
| ProductionCompletionLine | 17,352 | 11 | ProductionCompletionLineID |
| Routing | 83 | 6 | RoutingID |
| RoutingOperation | 310 | 9 | RoutingOperationID |
| WorkCenter | 5 | 8 | WorkCenterID |
| WorkCenterCalendar | 5,900 | 6 | WorkCenterCalendarID |
| WorkOrder | 13,668 | 16 | WorkOrderID |
| WorkOrderClose | 12,998 | 10 | WorkOrderCloseID |
| WorkOrderOperation | 50,969 | 12 | WorkOrderOperationID |
| WorkOrderOperationSchedule | 52,004 | 5 | WorkOrderOperationScheduleID |

## 3. Source data quality

- Source tables: 15.
- Source records: 329,249.
- Source attributes: 131.
- Source cells: 3,163,349.
- Missing cells: 41,634.
- Missing percentage: 1.316137%.
- Entirely empty attributes: 2.

Missing observations have been preserved and require contextual business interpretation.

## 4. Relationship assessment

| Parent | Child | Classification | Cardinality |
|---|---|---|---|
| BillOfMaterial | BillOfMaterialLine | Internal manufacturing | One-to-many |
| Employee | LaborTimeEntry | Cross-department | One-to-many |
| WorkOrder | MaterialIssue | Internal manufacturing | One-to-many |
| Item | MaterialIssueLine | Cross-department | One-to-many |
| MaterialIssue | MaterialIssueLine | Internal manufacturing | One-to-many |
| WorkOrder | ProductionCompletion | Internal manufacturing | One-to-many |
| Item | ProductionCompletionLine | Cross-department | One-to-many |
| ProductionCompletion | ProductionCompletionLine | Internal manufacturing | One-to-one |
| WorkCenter | RoughCutCapacityPlan | Cross-department | One-to-many |
| WorkCenter | RoutingOperation | Internal manufacturing | One-to-many |
| Routing | RoutingOperation | Internal manufacturing | One-to-many |
| WorkCenter | WorkCenterCalendar | Internal manufacturing | One-to-many |
| CostCenter | WorkOrder | Cross-department | One-to-many |
| Routing | WorkOrder | Internal manufacturing | One-to-many |
| BillOfMaterial | WorkOrder | Internal manufacturing | One-to-many |
| Item | WorkOrder | Cross-department | One-to-many |
| WorkOrder | WorkOrderClose | Internal manufacturing | One-to-one |
| WorkCenter | WorkOrderOperation | Internal manufacturing | One-to-many |
| WorkOrder | WorkOrderOperation | Internal manufacturing | One-to-many |
| WorkOrderOperation | WorkOrderOperationSchedule | Internal manufacturing | One-to-many |

Declared database relationships have been technically assessed. Analytical joins have not been approved.

## 5. Numeric precision

| Attribute | Populated values | Decimal scale |
|---|---:|---:|
| BillOfMaterial.StandardBatchQuantity | 83 | 1 |
| BillOfMaterialLine.QuantityPerUnit | 300 | 2 |
| BillOfMaterialLine.ScrapFactorPct | 300 | 4 |
| LaborTimeEntry.RegularHours | 68,859 | 2 |
| LaborTimeEntry.OvertimeHours | 68,859 | 2 |
| LaborTimeEntry.HourlyRateUsed | 68,859 | 2 |
| LaborTimeEntry.ExtendedLaborCost | 68,859 | 2 |
| MaterialIssueLine.QuantityIssued | 70,126 | 2 |
| MaterialIssueLine.ExtendedStandardCost | 70,126 | 2 |
| ProductionCompletionLine.QuantityCompleted | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardMaterialCost | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardDirectLaborCost | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardVariableOverheadCost | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardFixedOverheadCost | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardConversionCost | 17,352 | 2 |
| ProductionCompletionLine.ExtendedStandardTotalCost | 17,352 | 2 |
| RoutingOperation.OperationSequence | 310 | 0 |
| RoutingOperation.StandardSetupHours | 310 | 2 |
| RoutingOperation.StandardRunHoursPerUnit | 310 | 2 |
| RoutingOperation.StandardQueueDays | 310 | 0 |
| WorkCenter.NominalDailyCapacityHours | 5 | 2 |
| WorkCenter.IsActive | 5 | 0 |
| WorkCenterCalendar.IsWorkingDay | 5,900 | 0 |
| WorkCenterCalendar.AvailableHours | 5,900 | 2 |
| WorkOrder.PlannedQuantity | 13,668 | 2 |
| WorkOrderClose.MaterialVarianceAmount | 12,998 | 2 |
| WorkOrderClose.DirectLaborVarianceAmount | 12,998 | 2 |
| WorkOrderClose.OverheadVarianceAmount | 12,998 | 2 |
| WorkOrderClose.ConversionVarianceAmount | 12,998 | 2 |
| WorkOrderClose.TotalVarianceAmount | 12,998 | 2 |
| WorkOrderOperation.OperationSequence | 50,969 | 0 |
| WorkOrderOperation.PlannedQuantity | 50,969 | 2 |
| WorkOrderOperation.PlannedLoadHours | 50,969 | 2 |
| WorkOrderOperationSchedule.ScheduledHours | 52,004 | 2 |

Exact diagnostic totals are not automatically valid business measures. Monetary and quantity aggregation requires separate approval.

## 6. Temporal coverage

| Attribute | Earliest date | Latest date |
|---|---|---|
| BillOfMaterial.EffectiveStartDate | 2024-01-01 | 2024-01-01 |
| LaborTimeEntry.WorkDate | 2024-01-01 | 2026-12-11 |
| LaborTimeEntry.ApprovedDate | 2024-01-01 | 2026-12-11 |
| MaterialIssue.IssueDate | 2024-01-16 | 2026-12-31 |
| ProductionCompletion.CompletionDate | 2024-01-21 | 2026-12-31 |
| Routing.EffectiveStartDate | 2024-01-01 | 2024-01-01 |
| WorkCenterCalendar.CalendarDate | 2024-01-01 | 2027-03-25 |
| WorkOrder.ReleasedDate | 2024-01-05 | 2026-12-31 |
| WorkOrder.DueDate | 2024-01-21 | 2027-01-17 |
| WorkOrder.CompletedDate | 2024-01-23 | 2026-12-31 |
| WorkOrder.ClosedDate | 2024-02-01 | 2026-12-15 |
| WorkOrderClose.CloseDate | 2024-02-01 | 2026-12-15 |
| WorkOrderOperation.PlannedStartDate | 2024-01-16 | 2027-01-15 |
| WorkOrderOperation.PlannedEndDate | 2024-01-16 | 2027-01-15 |
| WorkOrderOperation.ActualStartDate | 2024-01-17 | 2026-12-31 |
| WorkOrderOperation.ActualEndDate | 2024-01-18 | 2026-12-31 |
| WorkOrderOperationSchedule.ScheduleDate | 2024-01-01 | 2027-01-15 |

## 7. Analytical capability screening

| Business area | Candidate fields |
|---|---:|
| Capacity and resource utilisation | 11 |
| Cross-department integration | 18 |
| Labour productivity | 21 |
| Manufacturing costs | 14 |
| Material consumption | 14 |
| Operational bottlenecks | 11 |
| Production completion | 13 |
| Production scheduling | 13 |
| Production volume | 7 |
| Quality and production losses | 1 |

Field-name screening is exploratory and does not establish confirmed KPI feasibility.

## 8. Governance and review requirements

| Category | Review requirement |
|---|---|
| Numeric interpretation | WorkOrderClose.MaterialVarianceAmount: negative values observed |
| Numeric interpretation | WorkOrderClose.DirectLaborVarianceAmount: negative values observed |
| Numeric interpretation | WorkOrderClose.OverheadVarianceAmount: negative values observed |
| Numeric interpretation | WorkOrderClose.ConversionVarianceAmount: negative values observed |
| Numeric interpretation | WorkOrderClose.TotalVarianceAmount: negative values observed |
| KPI continuity | Original enterprise manufacturing KPI register |
| Currency | Enterprise reporting currency remains unconfirmed |
| Manufacturing costs | Cost recognition and classification require review |
| Units of measure | Cross-item quantity aggregation not approved |
| Production performance | Production completion definitions require review |
| Capacity | Capacity utilisation formula not confirmed |
| Quality | Quality KPI feasibility remains provisional |
| Relationship governance | Analytical joins remain unapproved |
| Financial integration | Manufacturing-to-ledger integration not approved |
| Temporal governance | Manufacturing reporting cutoff not established |
| Data quality | Missing values require business interpretation |
| Predictive analytics | Future-information leakage must be prevented |
| Publication | Public portfolio disclosure requires review |

## 9. Assessment limitations

- No manufacturing business KPIs are certified.
- No manufacturing SQL views have been created.
- No analytical relationships have been activated.
- No source records have been modified.
- Enterprise reporting currency remains unconfirmed.
- Manufacturing cost recognition requires review.
- Production and capacity definitions remain provisional.
- Numeric totals are diagnostic rather than approved KPIs.

## 10. Next development stage

Stage 4.7.5.2 — Manufacturing Metric Definition.

The next stage will establish metric formulas, analytical grain, reporting denominators, source relationships and defensible benchmark calculations.