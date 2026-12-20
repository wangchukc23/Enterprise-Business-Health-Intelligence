-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Manufacturing analytical SQL package
-- Preflight run: 20261211_185756_713775
-- Business KPI approval: NOT COMPLETED
-- Reporting currency: NOT CONFIRMED
-- Execute only through controlled Script 33B2.

BEGIN TRANSACTION;

-- VIEW 01: vw_mfg_work_center
CREATE VIEW "vw_mfg_work_center" AS
SELECT
            WorkCenterID,
            WorkCenterCode,
            WorkCenterName,
            Department,
            WarehouseID,
            ManagerEmployeeID,
            CAST(NominalDailyCapacityHours AS REAL)
                AS NominalDailyCapacityHours,
            IsActive
        FROM WorkCenter;

-- VIEW 02: vw_mfg_bom_header
CREATE VIEW "vw_mfg_bom_header" AS
SELECT
            BOMID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status,
            CAST(StandardBatchQuantity AS REAL)
                AS StandardBatchQuantity
        FROM BillOfMaterial;

-- VIEW 03: vw_mfg_routing
CREATE VIEW "vw_mfg_routing" AS
SELECT
            RoutingID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status
        FROM Routing;

-- VIEW 04: vw_mfg_work_order
CREATE VIEW "vw_mfg_work_order" AS
SELECT
            WorkOrderID,
            WorkOrderNumber,
            ItemID,
            BOMID,
            RoutingID,
            WarehouseID,
            CAST(PlannedQuantity AS REAL)
                AS PlannedQuantity,
            ReleasedDate,
            DueDate,
            CompletedDate,
            ClosedDate,
            Status,
            CostCenterID,
            ReleasedByEmployeeID,
            ClosedByEmployeeID,
            SupplyPlanRecommendationID
        FROM WorkOrder;

-- VIEW 05: vw_mfg_completion_header
CREATE VIEW "vw_mfg_completion_header" AS
SELECT
            ProductionCompletionID,
            CompletionNumber,
            WorkOrderID,
            CompletionDate,
            WarehouseID,
            ReceivedByEmployeeID,
            Status
        FROM ProductionCompletion;

-- VIEW 06: vw_mfg_labor_entry
CREATE VIEW "vw_mfg_labor_entry" AS
SELECT
            LaborTimeEntryID,
            PayrollPeriodID,
            EmployeeID,
            WorkOrderID,
            WorkOrderOperationID,
            TimeClockEntryID,
            WorkDate,
            LaborType,

            CAST(RegularHours AS REAL)
                AS RegularHours,

            CAST(OvertimeHours AS REAL)
                AS OvertimeHours,

            CASE
                WHEN RegularHours IS NOT NULL
                 AND OvertimeHours IS NOT NULL
                THEN CAST(RegularHours AS REAL)
                   + CAST(OvertimeHours AS REAL)
            END AS TotalHours,

            CASE WHEN HourlyRateUsed IS NULL THEN NULL ELSE CAST(ROUND(CAST(HourlyRateUsed AS REAL) * 100.0, 0) AS INTEGER) END
                AS HourlyRateMinor,

            CASE WHEN ExtendedLaborCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(ExtendedLaborCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS RecordedLaborCostMinor,

            ApprovedByEmployeeID,
            ApprovedDate,

            CASE
                WHEN WorkOrderID IS NULL
                  OR TRIM(WorkOrderID) = ''
                THEN 'UNASSIGNED'
                ELSE 'ASSIGNED'
            END AS WorkOrderAssignment,

            0 AS OperationLinkApproved

        FROM LaborTimeEntry;

-- VIEW 07: vw_mfg_material_issue_header
CREATE VIEW "vw_mfg_material_issue_header" AS
SELECT
            MaterialIssueID,
            IssueNumber,
            WorkOrderID,
            IssueDate,
            WarehouseID,
            IssuedByEmployeeID,
            Status
        FROM MaterialIssue;

-- VIEW 08: vw_mfg_work_order_close
CREATE VIEW "vw_mfg_work_order_close" AS
SELECT
            WorkOrderCloseID,
            WorkOrderID,
            CloseDate,

            CASE WHEN MaterialVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(MaterialVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS MaterialVarianceMinor,

            CASE WHEN DirectLaborVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(DirectLaborVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS DirectLaborVarianceMinor,

            CASE WHEN OverheadVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(OverheadVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS OverheadVarianceMinor,

            CASE WHEN ConversionVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(ConversionVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS ConversionVarianceMinor,

            CASE WHEN TotalVarianceAmount IS NULL THEN NULL ELSE CAST(ROUND(CAST(TotalVarianceAmount AS REAL) * 100.0, 0) AS INTEGER) END
                AS TotalVarianceMinor,

            Status,
            ClosedByEmployeeID

        FROM WorkOrderClose;

-- VIEW 09: vw_mfg_bom_component
CREATE VIEW "vw_mfg_bom_component" AS
SELECT
            l.BOMLineID,
            l.BOMID,
            h.ParentItemID,
            l.ComponentItemID,
            l.LineNumber,
            CAST(l.QuantityPerUnit AS REAL)
                AS QuantityPerUnit,
            CAST(l.ScrapFactorPct AS REAL)
                AS RecordedScrapFactor,
            h.StandardBatchQuantity,
            h.EffectiveStartDate,
            h.EffectiveEndDate,
            h.Status AS BOMStatus,
            0 AS StandardConsumptionApproved
        FROM BillOfMaterialLine l
        LEFT JOIN vw_mfg_bom_header h
            ON l.BOMID = h.BOMID;

-- VIEW 10: vw_mfg_routing_operation
CREATE VIEW "vw_mfg_routing_operation" AS
SELECT
            o.RoutingOperationID,
            o.RoutingID,
            r.ParentItemID,
            o.OperationSequence,
            o.OperationCode,
            o.OperationName,
            o.WorkCenterID,
            CAST(o.StandardSetupHours AS REAL)
                AS StandardSetupHours,
            CAST(o.StandardRunHoursPerUnit AS REAL)
                AS StandardRunHoursPerUnit,
            CAST(o.StandardQueueDays AS REAL)
                AS StandardQueueDays,
            r.Status AS RoutingStatus
        FROM RoutingOperation o
        LEFT JOIN vw_mfg_routing r
            ON o.RoutingID = r.RoutingID;

-- VIEW 11: vw_mfg_completion_line
CREATE VIEW "vw_mfg_completion_line" AS
SELECT
            l.ProductionCompletionLineID,
            l.ProductionCompletionID,
            h.WorkOrderID,
            h.CompletionDate,
            h.Status AS CompletionStatus,
            l.LineNumber,
            l.ItemID,
            CAST(l.QuantityCompleted AS REAL)
                AS QuantityCompleted,

            CASE WHEN l.ExtendedStandardMaterialCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardMaterialCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS MaterialCostMinor,

            CASE WHEN l.ExtendedStandardDirectLaborCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardDirectLaborCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS DirectLaborCostMinor,

            CASE WHEN l.ExtendedStandardVariableOverheadCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardVariableOverheadCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS VariableOverheadCostMinor,

            CASE WHEN l.ExtendedStandardFixedOverheadCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardFixedOverheadCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS FixedOverheadCostMinor,

            CASE WHEN l.ExtendedStandardConversionCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardConversionCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS ConversionCostMinor,

            CASE WHEN l.ExtendedStandardTotalCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardTotalCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS TotalCostMinor

        FROM ProductionCompletionLine l
        LEFT JOIN vw_mfg_completion_header h
            ON l.ProductionCompletionID =
               h.ProductionCompletionID;

-- VIEW 12: vw_mfg_schedule_performance
CREATE VIEW "vw_mfg_schedule_performance" AS
WITH dates AS (
            SELECT
                WorkOrderID,
                ItemID,
                Status,
                ReleasedDate,
                DueDate,
                CompletedDate,

                julianday(date(CompletedDate))
                    - julianday(date(ReleasedDate))
                    AS RawProductionCycleDays,

                julianday(date(CompletedDate))
                    - julianday(date(DueDate))
                    AS RawCompletionDelayDays

            FROM vw_mfg_work_order
        )
        SELECT
            *,

            CASE
                WHEN RawProductionCycleDays >= 0
                THEN RawProductionCycleDays
            END AS ProductionCycleDays,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN CASE
                    WHEN RawCompletionDelayDays <= 0
                    THEN 1 ELSE 0
                END
            END AS OnTimeCompletion,

            CASE
                WHEN RawProductionCycleDays < 0
                    THEN 'INVALID_CYCLE'
                WHEN RawProductionCycleDays IS NULL
                  OR RawCompletionDelayDays IS NULL
                    THEN 'INELIGIBLE'
                WHEN RawCompletionDelayDays <= 0
                    THEN 'ON_TIME'
                ELSE 'LATE'
            END AS ScheduleStatus

        FROM dates;

-- VIEW 13: vw_mfg_labor_order
CREATE VIEW "vw_mfg_labor_order" AS
SELECT
            l.WorkOrderID,
            w.ItemID,
            COUNT(*) AS LaborEntries,
            SUM(l.RegularHours) AS RegularHours,
            SUM(l.OvertimeHours) AS OvertimeHours,
            SUM(l.TotalHours) AS TotalHours,
            SUM(l.RecordedLaborCostMinor)
                AS RecordedLaborCostMinor,

            SUM(
                CASE WHEN l.TotalHours IS NULL
                THEN 1 ELSE 0 END
            ) AS IncompleteHourEntries,

            CASE
                WHEN SUM(l.TotalHours) > 0
                THEN 100.0 * SUM(l.OvertimeHours)
                    / SUM(l.TotalHours)
            END AS OvertimeSharePct

        FROM vw_mfg_labor_entry l
        INNER JOIN vw_mfg_work_order w
            ON l.WorkOrderID = w.WorkOrderID

        WHERE l.WorkOrderAssignment = 'ASSIGNED'

        GROUP BY
            l.WorkOrderID,
            w.ItemID;

-- VIEW 14: vw_mfg_operation
CREATE VIEW "vw_mfg_operation" AS
SELECT
            o.WorkOrderOperationID,
            o.WorkOrderID,
            w.ItemID,
            o.RoutingOperationID,
            o.OperationSequence,
            o.WorkCenterID,
            CAST(o.PlannedQuantity AS REAL)
                AS PlannedQuantity,
            CAST(o.PlannedLoadHours AS REAL)
                AS PlannedLoadHours,
            o.PlannedStartDate,
            o.PlannedEndDate,
            o.ActualStartDate,
            o.ActualEndDate,
            o.Status,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN CASE
                    WHEN date(o.ActualEndDate)
                         <= date(o.PlannedEndDate)
                    THEN 1 ELSE 0
                END
            END AS OnTimeOperation

        FROM WorkOrderOperation o
        LEFT JOIN vw_mfg_work_order w
            ON o.WorkOrderID = w.WorkOrderID;

-- VIEW 15: vw_mfg_cost_variance
CREATE VIEW "vw_mfg_cost_variance" AS
SELECT
            *,

            DirectLaborVarianceMinor
                + OverheadVarianceMinor
                AS CalculatedConversionVarianceMinor,

            MaterialVarianceMinor
                + ConversionVarianceMinor
                AS CalculatedTotalVarianceMinor,

            ConversionVarianceMinor
                - DirectLaborVarianceMinor
                - OverheadVarianceMinor
                AS ConversionEquationDifferenceMinor,

            TotalVarianceMinor
                - MaterialVarianceMinor
                - ConversionVarianceMinor
                AS TotalEquationDifferenceMinor,

            0 AS VarianceSignApproved

        FROM vw_mfg_work_order_close;

-- VIEW 16: vw_mfg_production_attainment
CREATE VIEW "vw_mfg_production_attainment" AS
WITH completion AS (
            SELECT
                WorkOrderID,
                ItemID,
                COUNT(*) AS CompletionLineCount,
                SUM(
            CAST(
                ROUND(QuantityCompleted * 100, 0)
                AS INTEGER
            )
        )
                    AS CompletedQuantity
            FROM vw_mfg_completion_line
            GROUP BY WorkOrderID, ItemID
        )
        SELECT
            w.WorkOrderID,
            w.ItemID,
            w.Status,
            w.PlannedQuantity,
            COALESCE(c.CompletedQuantity, 0) / 100.0
            AS RecordedCompletedQuantity,
            COALESCE(c.CompletionLineCount, 0)
                AS CompletionLineCount,

            CASE
                WHEN w.PlannedQuantity IS NULL
                  OR w.PlannedQuantity <= 0
                    THEN 'INELIGIBLE'
                WHEN COALESCE(c.CompletionLineCount, 0) = 0
                    THEN 'NO_COMPLETION'
                WHEN c.CompletedQuantity >= CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
                    THEN 'FULL'
                ELSE 'PARTIAL'
            END AS QuantityStatus,

            CASE
                WHEN w.PlannedQuantity > 0
                THEN 100.0 *
                    COALESCE(c.CompletedQuantity, 0)
        / CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
            END AS ProductionAttainmentPct,

            CASE
                WHEN w.PlannedQuantity > 0
                 AND c.CompletedQuantity >= CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
                THEN 1 ELSE 0
            END AS MeetsPlannedQuantity

        FROM vw_mfg_work_order w
        LEFT JOIN completion c
            ON w.WorkOrderID = c.WorkOrderID
           AND w.ItemID = c.ItemID;

-- VIEW 17: vw_mfg_operation_schedule
CREATE VIEW "vw_mfg_operation_schedule" AS
SELECT
            s.WorkOrderOperationScheduleID,
            s.WorkOrderOperationID,
            o.WorkOrderID,
            s.WorkCenterID,
            o.WorkCenterID AS OperationWorkCenterID,
            s.ScheduleDate,
            CAST(s.ScheduledHours AS REAL)
                AS ScheduledHours,

            CASE
                WHEN s.WorkCenterID = o.WorkCenterID
                THEN 1 ELSE 0
            END AS WorkCenterConsistent

        FROM WorkOrderOperationSchedule s
        LEFT JOIN vw_mfg_operation o
            ON s.WorkOrderOperationID =
               o.WorkOrderOperationID;

-- VIEW 18: vw_mfg_material_issue_line
CREATE VIEW "vw_mfg_material_issue_line" AS
SELECT
            l.MaterialIssueLineID,
            l.MaterialIssueID,
            h.WorkOrderID,
            h.IssueDate,
            h.Status AS IssueStatus,
            l.BOMLineID,
            l.LineNumber,
            l.ItemID,

            CAST(l.QuantityIssued AS REAL)
                AS QuantityIssued,

            CASE WHEN l.ExtendedStandardCost IS NULL THEN NULL ELSE CAST(ROUND(CAST(l.ExtendedStandardCost AS REAL) * 100.0, 0) AS INTEGER) END
                AS RecordedStandardCostMinor,

            b.BOMID,
            b.ComponentItemID AS BOMComponentItemID,

            CASE
                WHEN b.BOMLineID IS NOT NULL
                 AND l.ItemID = b.ComponentItemID
                THEN 1 ELSE 0
            END AS ComponentMatchesBOM,

            0 AS ActualConsumptionApproved

        FROM MaterialIssueLine l

        LEFT JOIN vw_mfg_material_issue_header h
            ON l.MaterialIssueID = h.MaterialIssueID

        LEFT JOIN vw_mfg_bom_component b
            ON l.BOMLineID = b.BOMLineID;

-- VIEW 19: vw_mfg_standard_cost
CREATE VIEW "vw_mfg_standard_cost" AS
WITH costs AS (
            SELECT
                WorkOrderID,
                ItemID,
                COUNT(*) AS CompletionLines,
                SUM(QuantityCompleted)
                    AS CompletedQuantity,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(ConversionCostMinor)
                    AS ConversionCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor

            FROM vw_mfg_completion_line

            GROUP BY WorkOrderID, ItemID
        )
        SELECT
            w.WorkOrderID,
            w.ItemID,
            COALESCE(c.CompletionLines, 0)
                AS CompletionLines,
            c.CompletedQuantity,
            c.MaterialCostMinor,
            c.DirectLaborCostMinor,
            c.VariableOverheadCostMinor,
            c.FixedOverheadCostMinor,
            c.ConversionCostMinor,
            c.TotalCostMinor,

            CASE
                WHEN c.CompletedQuantity > 0
                THEN c.TotalCostMinor * 1.0
                    / c.CompletedQuantity
            END AS StandardCostPerUnitMinor,

            0 AS FinancialIntegrationApproved

        FROM vw_mfg_work_order w

        LEFT JOIN costs c
            ON w.WorkOrderID = c.WorkOrderID
           AND w.ItemID = c.ItemID;

-- VIEW 20: vw_mfg_monthly_performance
CREATE VIEW "vw_mfg_monthly_performance" AS
WITH releases AS (
            SELECT
                strftime('%Y-%m', ReleasedDate)
                    AS Period,
                COUNT(*) AS ReleasedWorkOrders
            FROM vw_mfg_work_order
            WHERE date(ReleasedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', ReleasedDate)
        ),
        completion AS (
            SELECT
                strftime('%Y-%m', CompletedDate)
                    AS Period,
                COUNT(*) AS RecordedCompletedOrders,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOrders,
                SUM(OnTimeCompletion)
                    AS OnTimeCompletedOrders,
                SUM(ProductionCycleDays)
                    AS ProductionCycleDaysTotal,
                COUNT(ProductionCycleDays)
                    AS ProductionCycleEligibleOrders
            FROM vw_mfg_schedule_performance
            WHERE date(CompletedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletedDate)
        ),
        costs AS (
            SELECT
                strftime('%Y-%m', CompletionDate)
                    AS Period,
                COUNT(*) AS CompletionLines,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor
            FROM vw_mfg_completion_line
            WHERE date(CompletionDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletionDate)
        ),
        periods AS (
            SELECT Period FROM releases
            UNION
            SELECT Period FROM completion
            UNION
            SELECT Period FROM costs
        )
        SELECT
            CAST(substr(p.Period, 1, 4) AS INTEGER)
                AS CalendarYear,

            CAST(substr(p.Period, 6, 2) AS INTEGER)
                AS CalendarMonth,

            p.Period,

            COALESCE(r.ReleasedWorkOrders, 0)
                AS ReleasedWorkOrders,

            COALESCE(c.RecordedCompletedOrders, 0)
                AS RecordedCompletedOrders,

            COALESCE(c.ScheduleEligibleOrders, 0)
                AS ScheduleEligibleOrders,

            COALESCE(c.OnTimeCompletedOrders, 0)
                AS OnTimeCompletedOrders,

            CASE
                WHEN c.ScheduleEligibleOrders > 0
                THEN 100.0 * c.OnTimeCompletedOrders
                    / c.ScheduleEligibleOrders
            END AS OnTimeCompletionPct,

            c.ProductionCycleDaysTotal,

            COALESCE(c.ProductionCycleEligibleOrders, 0)
                AS ProductionCycleEligibleOrders,

            CASE
                WHEN c.ProductionCycleEligibleOrders > 0
                THEN c.ProductionCycleDaysTotal
                    / c.ProductionCycleEligibleOrders
            END AS AverageProductionCycleDays,

            COALESCE(k.CompletionLines, 0)
                AS CompletionLines,

            k.MaterialCostMinor,
            k.DirectLaborCostMinor,
            k.VariableOverheadCostMinor,
            k.FixedOverheadCostMinor,
            k.TotalCostMinor

        FROM periods p

        LEFT JOIN releases r
            ON p.Period = r.Period

        LEFT JOIN completion c
            ON p.Period = c.Period

        LEFT JOIN costs k
            ON p.Period = k.Period;

-- VIEW 21: vw_mfg_daily_capacity
CREATE VIEW "vw_mfg_daily_capacity" AS
WITH calendar AS (
            SELECT
                WorkCenterID,
                date(CalendarDate) AS CalendarDate,
                COUNT(*) AS CalendarRecords,
                SUM(
            CAST(
                ROUND(
                    CAST(AvailableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        )
                    AS AvailableHours
            FROM WorkCenterCalendar
            GROUP BY WorkCenterID, date(CalendarDate)
        ),
        schedule AS (
            SELECT
                WorkCenterID,
                date(ScheduleDate) AS CalendarDate,
                COUNT(*) AS ScheduleRecords,
                SUM(
            CAST(
                ROUND(ScheduledHours * 100, 0)
                AS INTEGER
            )
        ) AS ScheduledHours,
                MIN(WorkCenterConsistent)
                    AS WorkCenterConsistent
            FROM vw_mfg_operation_schedule
            GROUP BY WorkCenterID, date(ScheduleDate)
        ),
        day_keys AS (
            SELECT WorkCenterID, CalendarDate
            FROM calendar

            UNION

            SELECT WorkCenterID, CalendarDate
            FROM schedule
        ),
        daily AS (
            SELECT
                k.WorkCenterID,
                k.CalendarDate,
                COALESCE(c.CalendarRecords, 0)
                    AS CalendarRecords,
                COALESCE(s.ScheduleRecords, 0)
                    AS ScheduleRecords,
                c.AvailableHours,
                COALESCE(s.ScheduledHours, 0)
                    AS ScheduledHours,
                COALESCE(s.WorkCenterConsistent, 1)
                    AS WorkCenterConsistent,

                CASE
                    WHEN c.CalendarRecords = 1
                     AND c.AvailableHours >= 0
                     AND COALESCE(s.ScheduledHours, 0) >= 0
                     AND COALESCE(
                         s.WorkCenterConsistent, 1
                     ) = 1
                    THEN 1 ELSE 0
                END AS CapacityEligible

            FROM day_keys k

            LEFT JOIN calendar c
                ON k.WorkCenterID = c.WorkCenterID
               AND k.CalendarDate = c.CalendarDate

            LEFT JOIN schedule s
                ON k.WorkCenterID = s.WorkCenterID
               AND k.CalendarDate = s.CalendarDate
        )
        SELECT
            WorkCenterID,
            CalendarDate,
            CalendarRecords,
            ScheduleRecords,
            AvailableHours / 100.0 AS AvailableHours,
            ScheduledHours / 100.0 AS ScheduledHours,
            WorkCenterConsistent,
            CapacityEligible,

            CASE
                WHEN CapacityEligible = 1
                 AND AvailableHours > 0
                THEN 100.0 * ScheduledHours
                    / AvailableHours
            END AS ScheduledLoadPct,

            CASE
                WHEN CapacityEligible = 1
                 AND ScheduledHours > AvailableHours
                THEN 1 ELSE 0
            END AS Overloaded,

            CASE
                WHEN CapacityEligible = 1
                THEN MAX(
            ScheduledHours - AvailableHours, 0
        ) / 100.0
            END AS OverloadHours

        FROM daily;

-- VIEW 22: vw_mfg_material_component
CREATE VIEW "vw_mfg_material_component" AS
SELECT
            WorkOrderID,
            ItemID,
            BOMLineID,
            COUNT(*) AS MaterialIssueLines,
            SUM(QuantityIssued)
                AS RecordedQuantityIssued,
            SUM(RecordedStandardCostMinor)
                AS RecordedStandardCostMinor,
            MIN(ComponentMatchesBOM)
                AS ComponentMatchesBOM,
            0 AS MaterialConsumptionEfficiencyApproved

        FROM vw_mfg_material_issue_line

        GROUP BY
            WorkOrderID,
            ItemID,
            BOMLineID;

-- VIEW 23: vw_mfg_item_performance
CREATE VIEW "vw_mfg_item_performance" AS
SELECT
            a.ItemID,
            COUNT(*) AS WorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN 1 ELSE 0 END
            ) AS EligibleWorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.PlannedQuantity END
            ) AS PlannedQuantity,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.RecordedCompletedQuantity END
            ) AS RecordedCompletedQuantity,

            SUM(a.MeetsPlannedQuantity)
                AS FullyProducedOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'PARTIAL'
                THEN 1 ELSE 0 END
            ) AS PartialOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'NO_COMPLETION'
                THEN 1 ELSE 0 END
            ) AS NoCompletionOrders,

            CASE
                WHEN SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                ) > 0

                THEN 100.0 * SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.RecordedCompletedQuantity END
                ) / SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                )
            END AS ProductionAttainmentPct,

            SUM(s.ScheduleEligible)
                AS ScheduleEligibleOrders,

            SUM(s.OnTimeCompletion)
                AS OnTimeCompletedOrders,

            CASE
                WHEN SUM(s.ScheduleEligible) > 0
                THEN 100.0 * SUM(s.OnTimeCompletion)
                    / SUM(s.ScheduleEligible)
            END AS OnTimeCompletionPct

        FROM vw_mfg_production_attainment a

        LEFT JOIN vw_mfg_schedule_performance s
            ON a.WorkOrderID = s.WorkOrderID

        GROUP BY a.ItemID;

-- VIEW 24: vw_mfg_work_center_performance
CREATE VIEW "vw_mfg_work_center_performance" AS
WITH capacity AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS CalendarScheduleDays,
                SUM(CapacityEligible)
                    AS EligibleDays,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN AvailableHours END
                ) AS AvailableHours,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN ScheduledHours END
                ) AS ScheduledHours,

                SUM(Overloaded) AS OverloadedDays,
                SUM(OverloadHours) AS OverloadHours

            FROM vw_mfg_daily_capacity
            GROUP BY WorkCenterID
        ),
        operations AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS ProductionOperations,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOperations,
                SUM(OnTimeOperation)
                    AS OnTimeOperations
            FROM vw_mfg_operation
            GROUP BY WorkCenterID
        )
        SELECT
            w.WorkCenterID,
            w.WorkCenterCode,
            w.WorkCenterName,
            c.CalendarScheduleDays,
            c.EligibleDays,
            c.AvailableHours,
            c.ScheduledHours,
            c.OverloadedDays,
            c.OverloadHours,

            CASE
                WHEN c.AvailableHours > 0
                THEN 100.0 * c.ScheduledHours
                    / c.AvailableHours
            END AS ScheduledLoadPct,

            CASE
                WHEN c.EligibleDays > 0
                THEN 100.0 * c.OverloadedDays
                    / c.EligibleDays
            END AS OverloadDayPct,

            o.ProductionOperations,
            o.ScheduleEligibleOperations,
            o.OnTimeOperations,

            CASE
                WHEN o.ScheduleEligibleOperations > 0
                THEN 100.0 * o.OnTimeOperations
                    / o.ScheduleEligibleOperations
            END AS OnTimeOperationPct,

            0 AS ActualUtilisationApproved

        FROM vw_mfg_work_center w

        LEFT JOIN capacity c
            ON w.WorkCenterID = c.WorkCenterID

        LEFT JOIN operations o
            ON w.WorkCenterID = o.WorkCenterID;

COMMIT;
