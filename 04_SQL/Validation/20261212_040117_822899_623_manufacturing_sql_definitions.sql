-- VIEW: vw_mfg_bom_component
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


-- VIEW: vw_mfg_bom_header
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


-- VIEW: vw_mfg_completion_header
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


-- VIEW: vw_mfg_completion_line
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


-- VIEW: vw_mfg_cost_variance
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


-- VIEW: vw_mfg_daily_capacity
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


-- VIEW: vw_mfg_item_performance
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


-- VIEW: vw_mfg_labor_entry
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


-- VIEW: vw_mfg_labor_order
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


-- VIEW: vw_mfg_material_component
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


-- VIEW: vw_mfg_material_issue_header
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


-- VIEW: vw_mfg_material_issue_line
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


-- VIEW: vw_mfg_monthly_performance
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


-- VIEW: vw_mfg_operation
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


-- VIEW: vw_mfg_operation_schedule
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


-- VIEW: vw_mfg_production_attainment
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


-- VIEW: vw_mfg_routing
CREATE VIEW "vw_mfg_routing" AS
SELECT
            RoutingID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status
        FROM Routing;


-- VIEW: vw_mfg_routing_operation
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


-- VIEW: vw_mfg_schedule_performance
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


-- VIEW: vw_mfg_standard_cost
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


-- VIEW: vw_mfg_work_center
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


-- VIEW: vw_mfg_work_center_performance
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


-- VIEW: vw_mfg_work_order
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


-- VIEW: vw_mfg_work_order_close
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


-- SOURCE TABLE: Account
CREATE TABLE "Account" (
    "AccountID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AccountNumber" TEXT,
    "AccountName" TEXT,
    "AccountType" TEXT,
    "AccountSubType" TEXT,
    "ParentAccountID" TEXT,
    "NormalBalance" TEXT,
    "IsActive" INTEGER
);


-- SOURCE TABLE: AttendanceException
CREATE TABLE "AttendanceException" (
    "AttendanceExceptionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "ShiftDefinitionID" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "TimeClockEntryID" TEXT,
    "ExceptionType" TEXT,
    "Severity" TEXT,
    "MinutesVariance" TEXT,
    "Status" TEXT,
    "ReviewedByEmployeeID" TEXT,
    "ReviewedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: BillOfMaterial
CREATE TABLE "BillOfMaterial" (
    "BOMID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "StandardBatchQuantity" TEXT
);


-- SOURCE TABLE: BillOfMaterialLine
CREATE TABLE "BillOfMaterialLine" (
    "BOMLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BOMID" TEXT COLLATE BINARY,
    "ComponentItemID" TEXT,
    "LineNumber" TEXT,
    "QuantityPerUnit" TEXT,
    "ScrapFactorPct" TEXT,
    FOREIGN KEY ("BOMID")
        REFERENCES "BillOfMaterial" ("BOMID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Budget
CREATE TABLE "Budget" (
    "BudgetID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FiscalYear" INTEGER,
    "CostCenterID" TEXT,
    "AccountID" TEXT COLLATE BINARY,
    "Month" INTEGER,
    "BudgetAmount" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: BudgetLine
CREATE TABLE "BudgetLine" (
    "BudgetLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FiscalYear" INTEGER,
    "Month" INTEGER,
    "AccountID" TEXT COLLATE BINARY,
    "CostCenterID" TEXT,
    "ItemID" TEXT,
    "WarehouseID" TEXT,
    "Quantity" TEXT,
    "UnitAmount" TEXT,
    "BudgetAmount" TEXT,
    "BudgetCategory" TEXT,
    "DriverType" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: CashReceipt
CREATE TABLE "CashReceipt" (
    "CashReceiptID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReceiptNumber" TEXT,
    "ReceiptDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "SalesInvoiceID" TEXT,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "DepositDate" TEXT,
    "RecordedByEmployeeID" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: CashReceiptApplication
CREATE TABLE "CashReceiptApplication" (
    "CashReceiptApplicationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CashReceiptID" TEXT COLLATE BINARY,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "ApplicationDate" TEXT,
    "AppliedAmount" TEXT,
    "AppliedByEmployeeID" TEXT,
    FOREIGN KEY ("CashReceiptID")
        REFERENCES "CashReceipt" ("CashReceiptID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: CostCenter
CREATE TABLE "CostCenter" (
    "CostCenterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CostCenterName" TEXT,
    "ParentCostCenterID" TEXT,
    "ManagerID" TEXT,
    "IsActive" INTEGER
);


-- SOURCE TABLE: CreditMemo
CREATE TABLE "CreditMemo" (
    "CreditMemoID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CreditMemoNumber" TEXT,
    "CreditMemoDate" TEXT,
    "SalesReturnID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "OriginalSalesInvoiceID" TEXT,
    "SubTotal" TEXT,
    "FreightCreditAmount" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);


-- SOURCE TABLE: CreditMemoLine
CREATE TABLE "CreditMemoLine" (
    "CreditMemoLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CreditMemoID" TEXT COLLATE BINARY,
    "SalesReturnLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("CreditMemoID")
        REFERENCES "CreditMemo" ("CreditMemoID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Customer
CREATE TABLE "Customer" (
    "CustomerID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CustomerName" TEXT,
    "ContactName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "PostalCode" TEXT,
    "Country" TEXT,
    "Phone" TEXT,
    "Email" TEXT,
    "CreditLimit" TEXT,
    "PaymentTerms" TEXT,
    "CustomerSince" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CustomerSegment" TEXT,
    "Industry" TEXT,
    "Region" TEXT,
    "IsActive" INTEGER
);


-- SOURCE TABLE: CustomerRefund
CREATE TABLE "CustomerRefund" (
    "CustomerRefundID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RefundNumber" TEXT,
    "RefundDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "CreditMemoID" TEXT COLLATE BINARY,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CreditMemoID")
        REFERENCES "CreditMemo" ("CreditMemoID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: DebtAgreement
CREATE TABLE "DebtAgreement" (
    "DebtAgreementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AgreementNumber" TEXT,
    "FixedAssetID" TEXT,
    "OriginationDate" TEXT,
    "PrincipalAmount" TEXT,
    "AnnualInterestRate" TEXT,
    "TermMonths" INTEGER,
    "PaymentStartDate" TEXT,
    "ScheduledPaymentAmount" TEXT,
    "NotesPayableAccountID" TEXT,
    "InterestExpenseAccountID" TEXT,
    "Status" TEXT
);


-- SOURCE TABLE: DebtScheduleLine
CREATE TABLE "DebtScheduleLine" (
    "DebtScheduleLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "DebtAgreementID" TEXT COLLATE BINARY,
    "PaymentSequence" INTEGER,
    "PaymentDate" TEXT,
    "BeginningPrincipal" TEXT,
    "PrincipalAmount" TEXT,
    "InterestAmount" TEXT,
    "PaymentAmount" TEXT,
    "EndingPrincipal" TEXT,
    "JournalEntryID" TEXT COLLATE BINARY,
    "Status" TEXT,
    FOREIGN KEY ("DebtAgreementID")
        REFERENCES "DebtAgreement" ("DebtAgreementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("JournalEntryID")
        REFERENCES "JournalEntry" ("JournalEntryID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: DemandForecast
CREATE TABLE "DemandForecast" (
    "DemandForecastID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ForecastWeekStartDate" TEXT,
    "ForecastWeekEndDate" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "BaselineForecastQuantity" TEXT,
    "ForecastQuantity" TEXT,
    "ForecastMethod" TEXT,
    "ForecastVersion" TEXT,
    "PlannerEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "IsCurrent" INTEGER,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: DisbursementPayment
CREATE TABLE "DisbursementPayment" (
    "DisbursementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PaymentNumber" TEXT,
    "PaymentDate" TEXT,
    "SupplierID" TEXT COLLATE BINARY,
    "PurchaseInvoiceID" TEXT COLLATE BINARY,
    "Amount" TEXT,
    "PaymentMethod" TEXT,
    "CheckNumber" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("PurchaseInvoiceID")
        REFERENCES "PurchaseInvoice" ("PurchaseInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Employee
CREATE TABLE "Employee" (
    "EmployeeID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeName" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "JobTitle" TEXT,
    "Email" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "HireDate" TEXT,
    "ManagerID" TEXT,
    "EmployeeNumber" TEXT,
    "EmploymentStatus" TEXT,
    "TerminationDate" TEXT,
    "TerminationReason" TEXT,
    "JobFamily" TEXT,
    "JobLevel" TEXT,
    "WorkLocation" TEXT,
    "IsActive" INTEGER,
    "AuthorizationLevel" TEXT,
    "PayClass" TEXT,
    "BaseHourlyRate" TEXT,
    "BaseAnnualSalary" TEXT,
    "StandardHoursPerWeek" TEXT,
    "OvertimeEligible" INTEGER,
    "MaxApprovalAmount" TEXT,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: EmployeeAbsence
CREATE TABLE "EmployeeAbsence" (
    "EmployeeAbsenceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "AbsenceDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "AbsenceType" TEXT,
    "HoursAbsent" TEXT,
    "IsPaid" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: EmployeeShiftAssignment
CREATE TABLE "EmployeeShiftAssignment" (
    "EmployeeShiftAssignmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "ShiftDefinitionID" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "WorkCenterID" TEXT,
    "IsPrimary" INTEGER,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: EmployeeShiftRoster
CREATE TABLE "EmployeeShiftRoster" (
    "EmployeeShiftRosterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "RosterDate" TEXT,
    "ShiftDefinitionID" TEXT COLLATE BINARY,
    "WorkCenterID" TEXT,
    "ScheduledStartTime" TEXT,
    "ScheduledEndTime" TEXT,
    "ScheduledHours" TEXT,
    "RosterStatus" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ShiftDefinitionID")
        REFERENCES "ShiftDefinition" ("ShiftDefinitionID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: FixedAsset
CREATE TABLE "FixedAsset" (
    "FixedAssetID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AssetCode" TEXT,
    "AssetDescription" TEXT,
    "AssetCategory" TEXT,
    "BehaviorGroup" TEXT,
    "ItemID" TEXT,
    "AssetAccountID" TEXT,
    "AccumulatedDepreciationAccountID" TEXT,
    "DepreciationDebitAccountID" TEXT,
    "CostCenterID" TEXT,
    "WarehouseID" TEXT,
    "WorkCenterID" TEXT,
    "InServiceDate" TEXT,
    "UsefulLifeMonths" INTEGER,
    "OriginalCost" TEXT,
    "OpeningAccumulatedDepreciation" TEXT,
    "ResidualValue" TEXT,
    "Status" TEXT,
    "DisposalDate" TEXT
);


-- SOURCE TABLE: FixedAssetEvent
CREATE TABLE "FixedAssetEvent" (
    "FixedAssetEventID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "FixedAssetID" TEXT COLLATE BINARY,
    "EventType" TEXT,
    "EventDate" TEXT,
    "Amount" TEXT,
    "PurchaseRequisitionID" TEXT,
    "PurchaseOrderID" TEXT,
    "GoodsReceiptID" TEXT,
    "PurchaseInvoiceID" TEXT,
    "PurchaseInvoiceLineID" TEXT,
    "DisbursementID" TEXT,
    "DebtAgreementID" TEXT,
    "JournalEntryID" TEXT COLLATE BINARY,
    "FinancingType" TEXT,
    "ProceedsAmount" TEXT,
    "Description" TEXT,
    FOREIGN KEY ("FixedAssetID")
        REFERENCES "FixedAsset" ("FixedAssetID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("JournalEntryID")
        REFERENCES "JournalEntry" ("JournalEntryID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: GLEntry
CREATE TABLE "GLEntry" (
    "GLEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PostingDate" TEXT,
    "AccountID" TEXT COLLATE BINARY,
    "Debit" TEXT,
    "Credit" TEXT,
    "VoucherType" TEXT,
    "VoucherNumber" TEXT,
    "SourceDocumentType" TEXT,
    "SourceDocumentID" TEXT,
    "SourceLineID" TEXT,
    "CostCenterID" TEXT,
    "Description" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    "FiscalYear" INTEGER,
    "FiscalPeriod" INTEGER,
    FOREIGN KEY ("AccountID")
        REFERENCES "Account" ("AccountID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: GoodsReceipt
CREATE TABLE "GoodsReceipt" (
    "GoodsReceiptID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReceiptNumber" TEXT,
    "ReceiptDate" TEXT,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: GoodsReceiptLine
CREATE TABLE "GoodsReceiptLine" (
    "GoodsReceiptLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "GoodsReceiptID" TEXT COLLATE BINARY,
    "POLineID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityReceived" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("GoodsReceiptID")
        REFERENCES "GoodsReceipt" ("GoodsReceiptID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("POLineID")
        REFERENCES "PurchaseOrderLine" ("POLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: InventoryPolicy
CREATE TABLE "InventoryPolicy" (
    "InventoryPolicyID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "PlanningGroup" TEXT,
    "PolicyType" TEXT,
    "SafetyStockQuantity" TEXT,
    "ReorderPointQuantity" TEXT,
    "ReorderQuantity" TEXT,
    "TargetDaysSupply" INTEGER,
    "PlanningLeadTimeDays" INTEGER,
    "PlannerEmployeeID" TEXT,
    "BuyerEmployeeID" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "IsActive" INTEGER,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Item
CREATE TABLE "Item" (
    "ItemID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ItemCode" TEXT,
    "ItemName" TEXT,
    "ItemGroup" TEXT,
    "ItemType" TEXT,
    "StandardCost" TEXT,
    "ListPrice" TEXT,
    "UnitOfMeasure" TEXT,
    "SupplyMode" TEXT,
    "ProductionLeadTimeDays" INTEGER,
    "StandardLaborHoursPerUnit" TEXT,
    "StandardDirectLaborCost" TEXT,
    "StandardVariableOverheadCost" TEXT,
    "StandardFixedOverheadCost" TEXT,
    "StandardConversionCost" TEXT,
    "RoutingID" TEXT,
    "InventoryAccountID" TEXT,
    "RevenueAccountID" TEXT,
    "COGSAccountID" TEXT,
    "PurchaseVarianceAccountID" TEXT,
    "TaxCategory" TEXT,
    "CollectionName" TEXT,
    "StyleFamily" TEXT,
    "PrimaryMaterial" TEXT,
    "Finish" TEXT,
    "Color" TEXT,
    "SizeDescriptor" TEXT,
    "LifecycleStatus" TEXT,
    "LaunchDate" TEXT,
    "IsActive" INTEGER
);


-- SOURCE TABLE: JournalEntry
CREATE TABLE "JournalEntry" (
    "JournalEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EntryNumber" TEXT,
    "PostingDate" TEXT,
    "EntryType" TEXT,
    "Description" TEXT,
    "TotalAmount" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "ReversesJournalEntryID" TEXT
);


-- SOURCE TABLE: LaborTimeEntry
CREATE TABLE "LaborTimeEntry" (
    "LaborTimeEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT,
    "EmployeeID" TEXT COLLATE BINARY,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "TimeClockEntryID" TEXT,
    "WorkDate" TEXT,
    "LaborType" TEXT,
    "RegularHours" TEXT,
    "OvertimeHours" TEXT,
    "HourlyRateUsed" TEXT,
    "ExtendedLaborCost" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: MaterialIssue
CREATE TABLE "MaterialIssue" (
    "MaterialIssueID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "IssueNumber" TEXT,
    "WorkOrderID" TEXT COLLATE BINARY,
    "IssueDate" TEXT,
    "WarehouseID" TEXT,
    "IssuedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: MaterialIssueLine
CREATE TABLE "MaterialIssueLine" (
    "MaterialIssueLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "MaterialIssueID" TEXT COLLATE BINARY,
    "BOMLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityIssued" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("MaterialIssueID")
        REFERENCES "MaterialIssue" ("MaterialIssueID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: MaterialRequirementPlan
CREATE TABLE "MaterialRequirementPlan" (
    "MaterialRequirementPlanID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "ParentItemID" TEXT,
    "ComponentItemID" TEXT,
    "WarehouseID" TEXT COLLATE BINARY,
    "SupplyPlanRecommendationID" TEXT,
    "GrossRequirementQuantity" TEXT,
    "ScheduledSupplyQuantity" TEXT,
    "ProjectedAvailableQuantity" TEXT,
    "NetRequirementQuantity" TEXT,
    "RecommendedOrderQuantity" TEXT,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: OvertimeApproval
CREATE TABLE "OvertimeApproval" (
    "OvertimeApprovalID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "WorkCenterID" TEXT,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "RequestedHours" TEXT,
    "ApprovedHours" TEXT,
    "ReasonCode" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PayrollLiabilityRemittance
CREATE TABLE "PayrollLiabilityRemittance" (
    "PayrollLiabilityRemittanceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT COLLATE BINARY,
    "LiabilityType" TEXT,
    "RemittanceDate" TEXT,
    "Amount" TEXT,
    "AgencyOrVendor" TEXT,
    "ReferenceNumber" TEXT,
    "ClearedDate" TEXT,
    "ApprovedByEmployeeID" TEXT,
    FOREIGN KEY ("PayrollPeriodID")
        REFERENCES "PayrollPeriod" ("PayrollPeriodID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PayrollPayment
CREATE TABLE "PayrollPayment" (
    "PayrollPaymentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollRegisterID" TEXT COLLATE BINARY,
    "PaymentDate" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "ClearedDate" TEXT,
    "RecordedByEmployeeID" TEXT,
    FOREIGN KEY ("PayrollRegisterID")
        REFERENCES "PayrollRegister" ("PayrollRegisterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PayrollPeriod
CREATE TABLE "PayrollPeriod" (
    "PayrollPeriodID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PeriodNumber" TEXT,
    "PeriodStartDate" TEXT,
    "PeriodEndDate" TEXT,
    "PayDate" TEXT,
    "FiscalYear" INTEGER,
    "FiscalPeriod" INTEGER,
    "Status" TEXT
);


-- SOURCE TABLE: PayrollRegister
CREATE TABLE "PayrollRegister" (
    "PayrollRegisterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollPeriodID" TEXT COLLATE BINARY,
    "EmployeeID" TEXT COLLATE BINARY,
    "CostCenterID" TEXT COLLATE BINARY,
    "GrossPay" TEXT,
    "EmployeeWithholdings" TEXT,
    "EmployerPayrollTax" TEXT,
    "EmployerBenefits" TEXT,
    "NetPay" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("PayrollPeriodID")
        REFERENCES "PayrollPeriod" ("PayrollPeriodID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PayrollRegisterLine
CREATE TABLE "PayrollRegisterLine" (
    "PayrollRegisterLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PayrollRegisterID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "LineType" TEXT,
    "Hours" TEXT,
    "Rate" TEXT,
    "Amount" TEXT,
    "WorkOrderID" TEXT,
    "LaborTimeEntryID" TEXT,
    FOREIGN KEY ("PayrollRegisterID")
        REFERENCES "PayrollRegister" ("PayrollRegisterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PriceList
CREATE TABLE "PriceList" (
    "PriceListID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PriceListName" TEXT,
    "ScopeType" TEXT,
    "CustomerID" TEXT,
    "CustomerSegment" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "CurrencyCode" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);


-- SOURCE TABLE: PriceListLine
CREATE TABLE "PriceListLine" (
    "PriceListLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PriceListID" TEXT COLLATE BINARY,
    "ItemID" TEXT COLLATE BINARY,
    "MinimumQuantity" INTEGER,
    "UnitPrice" TEXT,
    "MinimumUnitPrice" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("PriceListID")
        REFERENCES "PriceList" ("PriceListID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PriceOverrideApproval
CREATE TABLE "PriceOverrideApproval" (
    "PriceOverrideApprovalID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesOrderLineID" TEXT,
    "CustomerID" TEXT,
    "ItemID" TEXT,
    "RequestedByEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "RequestDate" TEXT,
    "ApprovedDate" TEXT,
    "ReferenceUnitPrice" TEXT,
    "RequestedUnitPrice" TEXT,
    "ApprovedUnitPrice" TEXT,
    "ReasonCode" TEXT,
    "Status" TEXT
);


-- SOURCE TABLE: ProductionCompletion
CREATE TABLE "ProductionCompletion" (
    "ProductionCompletionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "CompletionNumber" TEXT,
    "WorkOrderID" TEXT COLLATE BINARY,
    "CompletionDate" TEXT,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ProductionCompletionLine
CREATE TABLE "ProductionCompletionLine" (
    "ProductionCompletionLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ProductionCompletionID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityCompleted" TEXT,
    "ExtendedStandardMaterialCost" TEXT,
    "ExtendedStandardDirectLaborCost" TEXT,
    "ExtendedStandardVariableOverheadCost" TEXT,
    "ExtendedStandardFixedOverheadCost" TEXT,
    "ExtendedStandardConversionCost" TEXT,
    "ExtendedStandardTotalCost" TEXT,
    FOREIGN KEY ("ProductionCompletionID")
        REFERENCES "ProductionCompletion" ("ProductionCompletionID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PromotionProgram
CREATE TABLE "PromotionProgram" (
    "PromotionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PromotionCode" TEXT,
    "PromotionName" TEXT,
    "ScopeType" TEXT,
    "CustomerSegment" TEXT,
    "ItemGroup" TEXT,
    "CollectionName" TEXT,
    "DiscountPct" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);


-- SOURCE TABLE: PurchaseInvoice
CREATE TABLE "PurchaseInvoice" (
    "PurchaseInvoiceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "InvoiceNumber" TEXT,
    "InvoiceDate" TEXT,
    "ReceivedDate" TEXT,
    "DueDate" TEXT,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "SupplierID" TEXT COLLATE BINARY,
    "SubTotal" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PurchaseInvoiceLine
CREATE TABLE "PurchaseInvoiceLine" (
    "PILineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PurchaseInvoiceID" TEXT COLLATE BINARY,
    "POLineID" TEXT COLLATE BINARY,
    "GoodsReceiptLineID" TEXT,
    "AccrualJournalEntryID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "UnitCost" TEXT,
    "LineTotal" TEXT,
    FOREIGN KEY ("PurchaseInvoiceID")
        REFERENCES "PurchaseInvoice" ("PurchaseInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("POLineID")
        REFERENCES "PurchaseOrderLine" ("POLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PurchaseOrder
CREATE TABLE "PurchaseOrder" (
    "PurchaseOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PONumber" TEXT,
    "OrderDate" TEXT,
    "SupplierID" TEXT COLLATE BINARY,
    "RequisitionID" TEXT,
    "ExpectedDeliveryDate" TEXT,
    "Status" TEXT,
    "CreatedByEmployeeID" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "OrderTotal" TEXT,
    FOREIGN KEY ("SupplierID")
        REFERENCES "Supplier" ("SupplierID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PurchaseOrderLine
CREATE TABLE "PurchaseOrderLine" (
    "POLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PurchaseOrderID" TEXT COLLATE BINARY,
    "RequisitionID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "UnitCost" TEXT,
    "LineTotal" TEXT,
    FOREIGN KEY ("PurchaseOrderID")
        REFERENCES "PurchaseOrder" ("PurchaseOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("RequisitionID")
        REFERENCES "PurchaseRequisition" ("RequisitionID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: PurchaseRequisition
CREATE TABLE "PurchaseRequisition" (
    "RequisitionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RequisitionNumber" TEXT,
    "RequestDate" TEXT,
    "RequestedByEmployeeID" TEXT,
    "CostCenterID" TEXT,
    "ItemID" TEXT,
    "Quantity" TEXT,
    "EstimatedUnitCost" TEXT,
    "Justification" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "Status" TEXT,
    "SupplyPlanRecommendationID" TEXT
);


-- SOURCE TABLE: RoughCutCapacityPlan
CREATE TABLE "RoughCutCapacityPlan" (
    "RoughCutCapacityPlanID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "WorkCenterID" TEXT COLLATE BINARY,
    "ItemID" TEXT,
    "SupplyPlanRecommendationID" TEXT,
    "PlannedLoadHours" TEXT,
    "AvailableHours" TEXT,
    "UtilizationPct" TEXT,
    "CapacityStatus" TEXT,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Routing
CREATE TABLE "Routing" (
    "RoutingID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ParentItemID" TEXT,
    "VersionNumber" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT
);


-- SOURCE TABLE: RoutingOperation
CREATE TABLE "RoutingOperation" (
    "RoutingOperationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RoutingID" TEXT COLLATE BINARY,
    "OperationSequence" INTEGER,
    "OperationCode" TEXT,
    "OperationName" TEXT,
    "WorkCenterID" TEXT COLLATE BINARY,
    "StandardSetupHours" TEXT,
    "StandardRunHoursPerUnit" TEXT,
    "StandardQueueDays" INTEGER,
    FOREIGN KEY ("RoutingID")
        REFERENCES "Routing" ("RoutingID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesCommissionAccrual
CREATE TABLE "SalesCommissionAccrual" (
    "SalesCommissionAccrualID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AccrualNumber" TEXT,
    "AccrualDate" TEXT,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "SalesInvoiceLineID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "SalesCommissionRateID" TEXT COLLATE BINARY,
    "RevenueType" TEXT,
    "CustomerSegment" TEXT,
    "CommissionBaseAmount" TEXT,
    "CommissionRatePct" TEXT,
    "CommissionAmount" TEXT,
    "Status" TEXT,
    "CreatedByEmployeeID" TEXT,
    "CreatedDate" TEXT,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesCommissionRateID")
        REFERENCES "SalesCommissionRate" ("SalesCommissionRateID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesCommissionAdjustment
CREATE TABLE "SalesCommissionAdjustment" (
    "SalesCommissionAdjustmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "AdjustmentNumber" TEXT,
    "AdjustmentDate" TEXT,
    "SalesCommissionAccrualID" TEXT COLLATE BINARY,
    "CreditMemoID" TEXT,
    "CreditMemoLineID" TEXT,
    "SalesInvoiceID" TEXT,
    "SalesInvoiceLineID" TEXT,
    "SalesOrderID" TEXT,
    "CustomerID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CommissionBaseReductionAmount" TEXT,
    "CommissionRatePct" TEXT,
    "CommissionAdjustmentAmount" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("SalesCommissionAccrualID")
        REFERENCES "SalesCommissionAccrual" ("SalesCommissionAccrualID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesCommissionPayment
CREATE TABLE "SalesCommissionPayment" (
    "SalesCommissionPaymentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "PaymentNumber" TEXT,
    "PaymentDate" TEXT,
    "SalesRepEmployeeID" TEXT,
    "PeriodStartDate" TEXT,
    "PeriodEndDate" TEXT,
    "GrossAccrualAmount" TEXT,
    "AdjustmentAmount" TEXT,
    "NetPaymentAmount" TEXT,
    "PaymentMethod" TEXT,
    "ReferenceNumber" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ClearedDate" TEXT
);


-- SOURCE TABLE: SalesCommissionPaymentLine
CREATE TABLE "SalesCommissionPaymentLine" (
    "SalesCommissionPaymentLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesCommissionPaymentID" TEXT COLLATE BINARY,
    "SourceDocumentType" TEXT,
    "SourceDocumentID" TEXT,
    "SourceLineID" TEXT,
    "SalesRepEmployeeID" TEXT,
    "Amount" TEXT,
    FOREIGN KEY ("SalesCommissionPaymentID")
        REFERENCES "SalesCommissionPayment" ("SalesCommissionPaymentID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesCommissionRate
CREATE TABLE "SalesCommissionRate" (
    "SalesCommissionRateID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RevenueType" TEXT,
    "CustomerSegment" TEXT,
    "RatePct" TEXT,
    "EffectiveStartDate" TEXT,
    "EffectiveEndDate" TEXT,
    "Status" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT
);


-- SOURCE TABLE: SalesInvoice
CREATE TABLE "SalesInvoice" (
    "SalesInvoiceID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "InvoiceNumber" TEXT,
    "InvoiceDate" TEXT,
    "DueDate" TEXT,
    "SalesOrderID" TEXT COLLATE BINARY,
    "CustomerID" TEXT COLLATE BINARY,
    "SubTotal" TEXT,
    "FreightAmount" TEXT,
    "TaxAmount" TEXT,
    "GrandTotal" TEXT,
    "Status" TEXT,
    "PaymentDate" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesInvoiceLine
CREATE TABLE "SalesInvoiceLine" (
    "SalesInvoiceLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesInvoiceID" TEXT COLLATE BINARY,
    "SalesOrderLineID" TEXT COLLATE BINARY,
    "ShipmentLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("SalesInvoiceID")
        REFERENCES "SalesInvoice" ("SalesInvoiceID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesOrderLineID")
        REFERENCES "SalesOrderLine" ("SalesOrderLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesOrder
CREATE TABLE "SalesOrder" (
    "SalesOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "OrderNumber" TEXT,
    "OrderDate" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "RequestedDeliveryDate" TEXT,
    "Status" TEXT,
    "SalesRepEmployeeID" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "OrderTotal" TEXT,
    "FreightTerms" TEXT,
    "Notes" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesOrderLine
CREATE TABLE "SalesOrderLine" (
    "SalesOrderLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesOrderID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "Quantity" TEXT,
    "BaseListPrice" TEXT,
    "UnitPrice" TEXT,
    "Discount" TEXT,
    "LineTotal" TEXT,
    "PriceListLineID" TEXT,
    "PromotionID" TEXT,
    "PriceOverrideApprovalID" TEXT,
    "PricingMethod" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: SalesReturn
CREATE TABLE "SalesReturn" (
    "SalesReturnID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ReturnNumber" TEXT,
    "ReturnDate" TEXT,
    "CustomerID" TEXT,
    "SalesOrderID" TEXT,
    "WarehouseID" TEXT,
    "ReceivedByEmployeeID" TEXT,
    "ReasonCode" TEXT,
    "Status" TEXT
);


-- SOURCE TABLE: SalesReturnLine
CREATE TABLE "SalesReturnLine" (
    "SalesReturnLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SalesReturnID" TEXT COLLATE BINARY,
    "ShipmentLineID" TEXT,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityReturned" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("SalesReturnID")
        REFERENCES "SalesReturn" ("SalesReturnID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ServiceBillingLine
CREATE TABLE "ServiceBillingLine" (
    "ServiceBillingLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "SalesInvoiceLineID" TEXT,
    "BillingPeriodStartDate" TEXT,
    "BillingPeriodEndDate" TEXT,
    "BilledHours" TEXT,
    "HourlyRate" TEXT,
    "LineAmount" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ServiceEngagement
CREATE TABLE "ServiceEngagement" (
    "ServiceEngagementID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EngagementNumber" TEXT,
    "CustomerID" TEXT COLLATE BINARY,
    "SalesOrderID" TEXT,
    "SalesOrderLineID" TEXT,
    "ItemID" TEXT,
    "LeadEmployeeID" TEXT,
    "StartDate" TEXT,
    "EndDate" TEXT,
    "PlannedHours" TEXT,
    "HourlyRate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("CustomerID")
        REFERENCES "Customer" ("CustomerID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ServiceEngagementAssignment
CREATE TABLE "ServiceEngagementAssignment" (
    "ServiceEngagementAssignmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "EmployeeID" TEXT COLLATE BINARY,
    "AssignedRole" TEXT,
    "AssignedHours" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ServiceTimeEntry
CREATE TABLE "ServiceTimeEntry" (
    "ServiceTimeEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ServiceEngagementID" TEXT COLLATE BINARY,
    "ServiceEngagementAssignmentID" TEXT,
    "EmployeeID" TEXT COLLATE BINARY,
    "WorkDate" TEXT,
    "BillableHours" TEXT,
    "NonBillableHours" TEXT,
    "CostRateUsed" TEXT,
    "ExtendedCost" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    "BillingStatus" TEXT,
    FOREIGN KEY ("ServiceEngagementID")
        REFERENCES "ServiceEngagement" ("ServiceEngagementID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ShiftDefinition
CREATE TABLE "ShiftDefinition" (
    "ShiftDefinitionID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShiftCode" TEXT,
    "ShiftName" TEXT,
    "Department" TEXT,
    "WorkCenterID" TEXT,
    "StartTime" TEXT,
    "EndTime" TEXT,
    "StandardBreakMinutes" INTEGER,
    "ShiftType" TEXT,
    "IsOvernight" INTEGER,
    "IsActive" INTEGER
);


-- SOURCE TABLE: Shipment
CREATE TABLE "Shipment" (
    "ShipmentID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShipmentNumber" TEXT,
    "SalesOrderID" TEXT COLLATE BINARY,
    "ShipmentDate" TEXT,
    "WarehouseID" TEXT,
    "ShippedBy" TEXT,
    "TrackingNumber" TEXT,
    "Status" TEXT,
    "DeliveryDate" TEXT,
    "FreightCost" TEXT,
    "BillableFreightAmount" TEXT,
    FOREIGN KEY ("SalesOrderID")
        REFERENCES "SalesOrder" ("SalesOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: ShipmentLine
CREATE TABLE "ShipmentLine" (
    "ShipmentLineID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "ShipmentID" TEXT COLLATE BINARY,
    "SalesOrderLineID" TEXT COLLATE BINARY,
    "LineNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "QuantityShipped" TEXT,
    "ExtendedStandardCost" TEXT,
    FOREIGN KEY ("ShipmentID")
        REFERENCES "Shipment" ("ShipmentID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("SalesOrderLineID")
        REFERENCES "SalesOrderLine" ("SalesOrderLineID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Supplier
CREATE TABLE "Supplier" (
    "SupplierID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "SupplierName" TEXT,
    "ContactName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "PostalCode" TEXT,
    "Country" TEXT,
    "Phone" TEXT,
    "Email" TEXT,
    "PaymentTerms" TEXT,
    "IsApproved" INTEGER,
    "TaxID" TEXT,
    "BankAccount" TEXT,
    "SupplierCategory" TEXT,
    "SupplierRiskRating" TEXT,
    "DefaultCurrency" TEXT
);


-- SOURCE TABLE: SupplyPlanRecommendation
CREATE TABLE "SupplyPlanRecommendation" (
    "SupplyPlanRecommendationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "RecommendationDate" TEXT,
    "BucketWeekStartDate" TEXT,
    "BucketWeekEndDate" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT COLLATE BINARY,
    "RecommendationType" TEXT,
    "PriorityCode" TEXT,
    "SupplyMode" TEXT,
    "GrossRequirementQuantity" TEXT,
    "ProjectedAvailableQuantity" TEXT,
    "NetRequirementQuantity" TEXT,
    "RecommendedOrderQuantity" TEXT,
    "NeedByDate" TEXT,
    "ReleaseByDate" TEXT,
    "RecommendationStatus" TEXT,
    "DriverType" TEXT,
    "PlannerEmployeeID" TEXT,
    "ConvertedDocumentType" TEXT,
    "ConvertedDocumentID" TEXT,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WarehouseID")
        REFERENCES "Warehouse" ("WarehouseID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: TimeClockEntry
CREATE TABLE "TimeClockEntry" (
    "TimeClockEntryID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "ShiftDefinitionID" TEXT COLLATE BINARY,
    "EmployeeShiftRosterID" TEXT,
    "OvertimeApprovalID" TEXT,
    "WorkCenterID" TEXT,
    "WorkOrderID" TEXT,
    "WorkOrderOperationID" TEXT,
    "ClockInTime" TEXT,
    "ClockOutTime" TEXT,
    "BreakMinutes" INTEGER,
    "RegularHours" TEXT,
    "OvertimeHours" TEXT,
    "ClockStatus" TEXT,
    "ApprovedByEmployeeID" TEXT,
    "ApprovedDate" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("ShiftDefinitionID")
        REFERENCES "ShiftDefinition" ("ShiftDefinitionID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: TimeClockPunch
CREATE TABLE "TimeClockPunch" (
    "TimeClockPunchID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "EmployeeID" TEXT COLLATE BINARY,
    "PayrollPeriodID" TEXT,
    "WorkDate" TEXT,
    "EmployeeShiftRosterID" TEXT,
    "TimeClockEntryID" TEXT,
    "WorkCenterID" TEXT,
    "PunchTimestamp" TEXT,
    "PunchType" TEXT,
    "PunchSource" TEXT,
    "SequenceNumber" TEXT,
    FOREIGN KEY ("EmployeeID")
        REFERENCES "Employee" ("EmployeeID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: Warehouse
CREATE TABLE "Warehouse" (
    "WarehouseID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WarehouseName" TEXT,
    "Address" TEXT,
    "City" TEXT,
    "State" TEXT,
    "ManagerID" TEXT
);


-- SOURCE TABLE: WorkCenter
CREATE TABLE "WorkCenter" (
    "WorkCenterID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkCenterCode" TEXT,
    "WorkCenterName" TEXT,
    "Department" TEXT,
    "WarehouseID" TEXT,
    "ManagerEmployeeID" TEXT,
    "NominalDailyCapacityHours" TEXT,
    "IsActive" INTEGER
);


-- SOURCE TABLE: WorkCenterCalendar
CREATE TABLE "WorkCenterCalendar" (
    "WorkCenterCalendarID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkCenterID" TEXT COLLATE BINARY,
    "CalendarDate" TEXT,
    "IsWorkingDay" INTEGER,
    "AvailableHours" TEXT,
    "ExceptionReason" TEXT,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: WorkOrder
CREATE TABLE "WorkOrder" (
    "WorkOrderID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderNumber" TEXT,
    "ItemID" TEXT COLLATE BINARY,
    "BOMID" TEXT COLLATE BINARY,
    "RoutingID" TEXT COLLATE BINARY,
    "WarehouseID" TEXT,
    "PlannedQuantity" TEXT,
    "ReleasedDate" TEXT,
    "DueDate" TEXT,
    "CompletedDate" TEXT,
    "ClosedDate" TEXT,
    "Status" TEXT,
    "CostCenterID" TEXT COLLATE BINARY,
    "ReleasedByEmployeeID" TEXT,
    "ClosedByEmployeeID" TEXT,
    "SupplyPlanRecommendationID" TEXT,
    FOREIGN KEY ("ItemID")
        REFERENCES "Item" ("ItemID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("BOMID")
        REFERENCES "BillOfMaterial" ("BOMID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("RoutingID")
        REFERENCES "Routing" ("RoutingID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("CostCenterID")
        REFERENCES "CostCenter" ("CostCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: WorkOrderClose
CREATE TABLE "WorkOrderClose" (
    "WorkOrderCloseID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderID" TEXT COLLATE BINARY,
    "CloseDate" TEXT,
    "MaterialVarianceAmount" TEXT,
    "DirectLaborVarianceAmount" TEXT,
    "OverheadVarianceAmount" TEXT,
    "ConversionVarianceAmount" TEXT,
    "TotalVarianceAmount" TEXT,
    "Status" TEXT,
    "ClosedByEmployeeID" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: WorkOrderOperation
CREATE TABLE "WorkOrderOperation" (
    "WorkOrderOperationID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderID" TEXT COLLATE BINARY,
    "RoutingOperationID" TEXT,
    "OperationSequence" INTEGER,
    "WorkCenterID" TEXT COLLATE BINARY,
    "PlannedQuantity" TEXT,
    "PlannedLoadHours" TEXT,
    "PlannedStartDate" TEXT,
    "PlannedEndDate" TEXT,
    "ActualStartDate" TEXT,
    "ActualEndDate" TEXT,
    "Status" TEXT,
    FOREIGN KEY ("WorkOrderID")
        REFERENCES "WorkOrder" ("WorkOrderID") ON UPDATE NO ACTION ON DELETE NO ACTION,
    FOREIGN KEY ("WorkCenterID")
        REFERENCES "WorkCenter" ("WorkCenterID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: WorkOrderOperationSchedule
CREATE TABLE "WorkOrderOperationSchedule" (
    "WorkOrderOperationScheduleID" TEXT COLLATE BINARY NOT NULL PRIMARY KEY,
    "WorkOrderOperationID" TEXT COLLATE BINARY,
    "WorkCenterID" TEXT,
    "ScheduleDate" TEXT,
    "ScheduledHours" TEXT,
    FOREIGN KEY ("WorkOrderOperationID")
        REFERENCES "WorkOrderOperation" ("WorkOrderOperationID") ON UPDATE NO ACTION ON DELETE NO ACTION
);


-- SOURCE TABLE: audit_data_loading
CREATE TABLE audit_data_loading (

    load_id INTEGER PRIMARY KEY,

    table_name TEXT NOT NULL,

    source_file TEXT NOT NULL,

    expected_records INTEGER,

    loaded_records INTEGER,

    load_started_at TEXT,

    load_completed_at TEXT,

    load_status TEXT NOT NULL,

    error_message TEXT

);


-- SOURCE TABLE: audit_database_validation
CREATE TABLE audit_database_validation (

    validation_id INTEGER PRIMARY KEY,

    validation_stage TEXT NOT NULL,

    validation_test TEXT NOT NULL,

    expected_result TEXT,

    actual_result TEXT,

    validation_status TEXT NOT NULL,

    validated_at TEXT DEFAULT CURRENT_TIMESTAMP

);


-- SOURCE TABLE: audit_project_metadata
CREATE TABLE audit_project_metadata (

    metadata_id INTEGER PRIMARY KEY,

    project_name TEXT NOT NULL,

    dataset_name TEXT NOT NULL,

    database_engine TEXT NOT NULL,

    expected_tables INTEGER NOT NULL,

    expected_records INTEGER NOT NULL,

    expected_columns INTEGER NOT NULL,

    database_created_at TEXT NOT NULL,

    project_status TEXT NOT NULL

);
