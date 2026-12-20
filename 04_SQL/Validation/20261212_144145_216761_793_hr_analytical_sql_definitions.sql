-- HR analytical SQL definitions
-- Run ID: 20261212_144145_216761
-- Script version: 1.0

-- Analytical grain: EmployeeID
CREATE VIEW "vw_hr_employee" AS
SELECT
        EmployeeID,
        CostCenterID,
        JobFamily,
        JobLevel,
        WorkLocation,
        HireDate,
        TerminationDate,
        EmploymentStatus,
        IsActive,
        PayClass,
        OvertimeEligible,
        CAST(
            NULLIF(TRIM(StandardHoursPerWeek), '')
            AS REAL
        ) AS StandardHoursPerWeek
    FROM Employee;

-- Analytical grain: CostCenterID
CREATE VIEW "vw_hr_cost_center" AS
SELECT
        CostCenterID,
        CostCenterName,
        ParentCostCenterID,
        IsActive
    FROM CostCenter;

-- Analytical grain: CostCenterKey | EmploymentStatusKey
CREATE VIEW "vw_hr_workforce_composition" AS
SELECT
        COALESCE(
            CAST(CostCenterID AS TEXT),
            '__MISSING__'
        ) AS CostCenterKey,

        COALESCE(
            NULLIF(TRIM(EmploymentStatus), ''),
            '__MISSING__'
        ) AS EmploymentStatusKey,

        COUNT(*) AS RecordedEmployeeCount,

        SUM(
            CASE WHEN IsActive = 1
            THEN 1 ELSE 0 END
        ) AS RecordedActiveCount,

        SUM(
            CASE WHEN IsActive = 0
            THEN 1 ELSE 0 END
        ) AS RecordedInactiveCount,

        SUM(
            CASE
                WHEN IsActive IS NULL
                  OR IsActive NOT IN (0, 1)
                THEN 1 ELSE 0
            END
        ) AS UnknownActiveStatusCount

    FROM vw_hr_employee

    GROUP BY
        CostCenterKey,
        EmploymentStatusKey;

-- Analytical grain: EmployeeID | EventType
CREATE VIEW "vw_hr_employment_events" AS
SELECT
        EmployeeID,
        'Hire' AS EventType,
        HireDate AS EventDate,
        CostCenterID AS CurrentCostCenterID
    FROM vw_hr_employee
    WHERE NULLIF(TRIM(HireDate), '') IS NOT NULL

    UNION ALL

    SELECT
        EmployeeID,
        'Termination' AS EventType,
        TerminationDate AS EventDate,
        CostCenterID AS CurrentCostCenterID
    FROM vw_hr_employee
    WHERE NULLIF(TRIM(TerminationDate), '') IS NOT NULL;

-- Analytical grain: ShiftDefinitionID
CREATE VIEW "vw_hr_shift_definition" AS
SELECT
        ShiftDefinitionID,
        ShiftCode,
        ShiftName,
        Department,
        WorkCenterID AS RecordedWorkCenterID,
        StartTime,
        EndTime,
        StandardBreakMinutes,
        ShiftType,
        IsOvernight,
        IsActive
    FROM ShiftDefinition;

-- Analytical grain: EmployeeShiftAssignmentID
CREATE VIEW "vw_hr_shift_assignment" AS
SELECT
        EmployeeShiftAssignmentID,
        EmployeeID,
        ShiftDefinitionID,
        EffectiveStartDate,
        EffectiveEndDate,
        WorkCenterID AS RecordedWorkCenterID,
        IsPrimary,

        CASE
            WHEN NULLIF(
                TRIM(EffectiveEndDate), ''
            ) IS NULL
            THEN 1 ELSE 0
        END AS IsOpenEnded

    FROM EmployeeShiftAssignment;

-- Analytical grain: EmployeeShiftRosterID
CREATE VIEW "vw_hr_shift_roster" AS
SELECT
        EmployeeShiftRosterID,
        EmployeeID,
        RosterDate,
        ShiftDefinitionID,
        WorkCenterID AS RecordedWorkCenterID,
        ScheduledStartTime,
        ScheduledEndTime,

        CAST(
            NULLIF(TRIM(ScheduledHours), '')
            AS REAL
        ) AS ScheduledHours,

        RosterStatus

    FROM EmployeeShiftRoster;

-- Analytical grain: YearMonth
CREATE VIEW "vw_hr_monthly_schedule" AS
SELECT
        COALESCE(
            strftime('%Y-%m', RosterDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS RosterRecords,

        COUNT(
            DISTINCT EmployeeID
        ) AS DistinctScheduledEmployees,

        SUM(ScheduledHours) AS RecordedScheduledHours,

        COUNT(*) - COUNT(
            ScheduledHours
        ) AS MissingScheduledHoursRecords

    FROM vw_hr_shift_roster
    GROUP BY YearMonth;

-- Analytical grain: TimeClockEntryID
CREATE VIEW "vw_hr_time_clock" AS
SELECT
        TimeClockEntryID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        ShiftDefinitionID,
        EmployeeShiftRosterID,

        OvertimeApprovalID AS RecordedOvertimeApprovalID,

        WorkCenterID AS RecordedWorkCenterID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        ClockInTime,
        ClockOutTime,
        BreakMinutes,

        CAST(
            NULLIF(TRIM(RegularHours), '')
            AS REAL
        ) AS RegularHours,

        CAST(
            NULLIF(TRIM(OvertimeHours), '')
            AS REAL
        ) AS OvertimeHours,

        CASE
            WHEN NULLIF(TRIM(RegularHours), '') IS NULL
              OR NULLIF(TRIM(OvertimeHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(RegularHours AS REAL)
                + CAST(OvertimeHours AS REAL)

        END AS RecordedTotalHours,

        ClockStatus,

        CASE
            WHEN NULLIF(TRIM(ClockInTime), '') IS NULL
              OR NULLIF(TRIM(ClockOutTime), '') IS NULL
            THEN 1 ELSE 0
        END AS IncompleteClockFlag

    FROM TimeClockEntry;

-- Analytical grain: TimeClockPunchID
CREATE VIEW "vw_hr_time_clock_punch" AS
SELECT
        TimeClockPunchID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        EmployeeShiftRosterID,
        TimeClockEntryID,
        WorkCenterID AS RecordedWorkCenterID,
        PunchTimestamp,
        PunchType,
        PunchSource,
        SequenceNumber

    FROM TimeClockPunch;

-- Analytical grain: TimeClockEntryID
CREATE VIEW "vw_hr_punch_reconciliation" AS
WITH punch_summary AS (

        SELECT
            TimeClockEntryID,
            COUNT(*) AS PunchCount,

            COUNT(
                DISTINCT SequenceNumber
            ) AS DistinctSequenceCount,

            COUNT(*) - COUNT(
                SequenceNumber
            ) AS MissingSequenceCount

        FROM vw_hr_time_clock_punch

        WHERE TimeClockEntryID IS NOT NULL

        GROUP BY TimeClockEntryID
    )

    SELECT
        c.TimeClockEntryID,
        c.EmployeeID,
        c.WorkDate,

        COALESCE(
            p.PunchCount, 0
        ) AS PunchCount,

        COALESCE(
            p.DistinctSequenceCount, 0
        ) AS DistinctSequenceCount,

        COALESCE(
            p.MissingSequenceCount, 0
        ) AS MissingSequenceCount,

        CASE
            WHEN COALESCE(p.PunchCount, 0) % 2 = 1
            THEN 1 ELSE 0
        END AS OddPunchCountFlag,

        CASE
            WHEN p.TimeClockEntryID IS NULL
            THEN 1 ELSE 0
        END AS NoPunchRecordsFlag

    FROM vw_hr_time_clock c

    LEFT JOIN punch_summary p
        ON c.TimeClockEntryID = p.TimeClockEntryID;

-- Analytical grain: AttendanceExceptionID
CREATE VIEW "vw_hr_attendance_exception" AS
SELECT
        AttendanceExceptionID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        ShiftDefinitionID,
        EmployeeShiftRosterID,
        TimeClockEntryID,
        ExceptionType,
        Severity,

        CAST(
            NULLIF(TRIM(MinutesVariance), '')
            AS REAL
        ) AS MinutesVariance,

        Status,
        ReviewedDate

    FROM AttendanceException;

-- Analytical grain: YearMonth
CREATE VIEW "vw_hr_monthly_attendance" AS
SELECT
        COALESCE(
            strftime('%Y-%m', WorkDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS ClockRecords,

        COUNT(
            DISTINCT EmployeeID
        ) AS DistinctRecordedEmployees,

        SUM(RegularHours) AS RecordedRegularHours,
        SUM(OvertimeHours) AS RecordedOvertimeHours,
        SUM(RecordedTotalHours) AS RecordedTotalHours,

        SUM(
            IncompleteClockFlag
        ) AS IncompleteClockRecords,

        COUNT(*) - COUNT(
            RecordedTotalHours
        ) AS MissingTotalHoursRecords

    FROM vw_hr_time_clock

    GROUP BY YearMonth;

-- Analytical grain: EmployeeAbsenceID
CREATE VIEW "vw_hr_absence" AS
SELECT
        EmployeeAbsenceID,
        EmployeeID,
        PayrollPeriodID,
        AbsenceDate,
        EmployeeShiftRosterID,
        AbsenceType,

        CAST(
            NULLIF(TRIM(HoursAbsent), '')
            AS REAL
        ) AS HoursAbsent,

        IsPaid,
        ApprovedDate

    FROM EmployeeAbsence;

-- Analytical grain: YearMonth
CREATE VIEW "vw_hr_monthly_absence" AS
SELECT
        COALESCE(
            strftime('%Y-%m', AbsenceDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS AbsenceRecords,

        SUM(HoursAbsent) AS RecordedAbsenceHours,

        SUM(
            CASE WHEN IsPaid = 1
            THEN HoursAbsent ELSE 0 END
        ) AS RecordedPaidAbsenceHours,

        SUM(
            CASE WHEN IsPaid = 0
            THEN HoursAbsent ELSE 0 END
        ) AS RecordedUnpaidAbsenceHours,

        SUM(
            CASE
                WHEN IsPaid IS NULL
                  OR IsPaid NOT IN (0, 1)
                THEN HoursAbsent ELSE 0
            END
        ) AS UnknownPaymentStatusHours,

        COUNT(*) - COUNT(
            HoursAbsent
        ) AS MissingAbsenceHoursRecords

    FROM vw_hr_absence

    GROUP BY YearMonth;

-- Analytical grain: OvertimeApprovalID
CREATE VIEW "vw_hr_overtime_approval" AS
SELECT
        OvertimeApprovalID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        EmployeeShiftRosterID,
        WorkCenterID AS RecordedWorkCenterID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        CAST(
            NULLIF(TRIM(RequestedHours), '')
            AS REAL
        ) AS RequestedHours,

        CAST(
            NULLIF(TRIM(ApprovedHours), '')
            AS REAL
        ) AS ApprovedHours,

        ReasonCode,
        ApprovedDate,
        Status

    FROM OvertimeApproval;

-- Analytical grain: YearMonth
CREATE VIEW "vw_hr_monthly_overtime" AS
WITH approvals AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            COUNT(*) AS ApprovalRecords,

            SUM(RequestedHours)
                AS RecordedRequestedHours,

            SUM(ApprovedHours)
                AS RecordedApprovedHours

        FROM vw_hr_overtime_approval

        GROUP BY YearMonth
    ),

    clock AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(OvertimeHours)
                AS RecordedClockOvertimeHours

        FROM vw_hr_time_clock

        GROUP BY YearMonth
    ),

    months AS (

        SELECT YearMonth FROM approvals

        UNION

        SELECT YearMonth FROM clock
    )

    SELECT
        m.YearMonth,
        a.ApprovalRecords,
        a.RecordedRequestedHours,
        a.RecordedApprovedHours,
        c.RecordedClockOvertimeHours

    FROM months m

    LEFT JOIN approvals a
        ON m.YearMonth = a.YearMonth

    LEFT JOIN clock c
        ON m.YearMonth = c.YearMonth;

-- Analytical grain: LaborTimeEntryID
CREATE VIEW "vw_hr_manufacturing_labor" AS
SELECT
        LaborTimeEntryID,
        PayrollPeriodID,
        EmployeeID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        TimeClockEntryID,
        WorkDate,
        LaborType,

        CAST(
            NULLIF(TRIM(RegularHours), '')
            AS REAL
        ) AS RegularHours,

        CAST(
            NULLIF(TRIM(OvertimeHours), '')
            AS REAL
        ) AS OvertimeHours,

        CASE
            WHEN NULLIF(TRIM(RegularHours), '') IS NULL
              OR NULLIF(TRIM(OvertimeHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(RegularHours AS REAL)
                + CAST(OvertimeHours AS REAL)

        END AS RecordedAllocatedHours

    FROM LaborTimeEntry;

-- Analytical grain: ServiceEngagementAssignmentID
CREATE VIEW "vw_hr_service_assignment" AS
SELECT
        ServiceEngagementAssignmentID,
        ServiceEngagementID,
        EmployeeID,
        AssignedRole,

        CAST(
            NULLIF(TRIM(AssignedHours), '')
            AS REAL
        ) AS AssignedHours,

        Status

    FROM ServiceEngagementAssignment;

-- Analytical grain: ServiceTimeEntryID
CREATE VIEW "vw_hr_service_labor" AS
SELECT
        ServiceTimeEntryID,
        ServiceEngagementID,
        ServiceEngagementAssignmentID,
        EmployeeID,
        WorkDate,

        CAST(
            NULLIF(TRIM(BillableHours), '')
            AS REAL
        ) AS BillableHours,

        CAST(
            NULLIF(TRIM(NonBillableHours), '')
            AS REAL
        ) AS NonBillableHours,

        CASE
            WHEN NULLIF(TRIM(BillableHours), '') IS NULL
              OR NULLIF(TRIM(NonBillableHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(BillableHours AS REAL)
                + CAST(NonBillableHours AS REAL)

        END AS RecordedServiceHours,

        BillingStatus

    FROM ServiceTimeEntry;

-- Analytical grain: EmployeeID | WorkDate
CREATE VIEW "vw_hr_labor_reconciliation" AS
WITH clock AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ClockRecords,
            SUM(RecordedTotalHours) AS ClockHours

        FROM vw_hr_time_clock

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    manufacturing AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ManufacturingRecords,

            SUM(RecordedAllocatedHours)
                AS ManufacturingHours

        FROM vw_hr_manufacturing_labor

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    service AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ServiceRecords,

            SUM(RecordedServiceHours)
                AS ServiceHours

        FROM vw_hr_service_labor

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    employee_days AS (

        SELECT EmployeeID, WorkDate FROM clock

        UNION

        SELECT EmployeeID, WorkDate FROM manufacturing

        UNION

        SELECT EmployeeID, WorkDate FROM service
    )

    SELECT
        d.EmployeeID,
        d.WorkDate,

        c.ClockRecords,
        c.ClockHours,

        m.ManufacturingRecords,
        m.ManufacturingHours,

        s.ServiceRecords,
        s.ServiceHours,

        CASE
            WHEN c.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasClockRecords,

        CASE
            WHEN m.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasManufacturingRecords,

        CASE
            WHEN s.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasServiceRecords,

        CASE
            WHEN c.ClockHours IS NOT NULL
             AND m.ManufacturingHours IS NOT NULL

            THEN c.ClockHours - m.ManufacturingHours

            ELSE NULL
        END AS ClockManufacturingDifference

    FROM employee_days d

    LEFT JOIN clock c
        ON d.EmployeeID = c.EmployeeID
       AND d.WorkDate = c.WorkDate

    LEFT JOIN manufacturing m
        ON d.EmployeeID = m.EmployeeID
       AND d.WorkDate = m.WorkDate

    LEFT JOIN service s
        ON d.EmployeeID = s.EmployeeID
       AND d.WorkDate = s.WorkDate;

-- Analytical grain: TimeClockEntryID
CREATE VIEW "vw_hr_roster_reconciliation" AS
SELECT
        c.TimeClockEntryID,
        c.EmployeeID,
        c.WorkDate,
        c.EmployeeShiftRosterID,

        r.RosterDate,
        r.ScheduledHours,
        c.RecordedTotalHours,

        CASE
            WHEN c.EmployeeShiftRosterID IS NULL
              OR TRIM(c.EmployeeShiftRosterID) = ''
            THEN 'MISSING_REFERENCE'

            WHEN r.EmployeeShiftRosterID IS NULL
            THEN 'UNMATCHED_REFERENCE'

            WHEN c.EmployeeID IS NOT r.EmployeeID
            THEN 'EMPLOYEE_MISMATCH'

            WHEN c.WorkDate IS NOT r.RosterDate
            THEN 'DATE_MISMATCH'

            WHEN c.ShiftDefinitionID
                 IS NOT r.ShiftDefinitionID
            THEN 'SHIFT_MISMATCH'

            ELSE 'EXACT_CONSISTENT_MATCH'

        END AS ReconciliationStatus,

        CASE
            WHEN r.EmployeeShiftRosterID IS NOT NULL
             AND c.EmployeeID = r.EmployeeID
             AND c.WorkDate = r.RosterDate
             AND c.ShiftDefinitionID = r.ShiftDefinitionID

            THEN c.RecordedTotalHours - r.ScheduledHours

            ELSE NULL

        END AS RecordedScheduleHoursDifference

    FROM vw_hr_time_clock c

    LEFT JOIN vw_hr_shift_roster r

        ON c.EmployeeShiftRosterID
           = r.EmployeeShiftRosterID;

-- Analytical grain: CostCenterKey
CREATE VIEW "vw_hr_cost_center_performance" AS
SELECT
        COALESCE(
            CAST(e.CostCenterID AS TEXT),
            '__MISSING__'
        ) AS CostCenterKey,

        MAX(c.CostCenterName) AS CostCenterName,

        COUNT(*) AS RecordedEmployeeCount,

        SUM(
            CASE WHEN e.IsActive = 1
            THEN 1 ELSE 0 END
        ) AS RecordedActiveCount,

        SUM(
            CASE WHEN e.IsActive = 0
            THEN 1 ELSE 0 END
        ) AS RecordedInactiveCount,

        SUM(
            CASE WHEN c.CostCenterID IS NULL
            THEN 1 ELSE 0 END
        ) AS UnmatchedCostCenterRecords

    FROM vw_hr_employee e

    LEFT JOIN vw_hr_cost_center c
        ON e.CostCenterID = c.CostCenterID

    GROUP BY CostCenterKey;

-- Analytical grain: YearMonth
CREATE VIEW "vw_hr_monthly_performance" AS
WITH manufacturing AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(RecordedAllocatedHours)
                AS ManufacturingAllocatedHours

        FROM vw_hr_manufacturing_labor

        GROUP BY YearMonth
    ),

    service AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(BillableHours)
                AS ServiceBillableHours,

            SUM(NonBillableHours)
                AS ServiceNonBillableHours

        FROM vw_hr_service_labor

        GROUP BY YearMonth
    ),

    events AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', EventDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(
                CASE WHEN EventType = 'Hire'
                THEN 1 ELSE 0 END
            ) AS RecordedHireEvents,

            SUM(
                CASE WHEN EventType = 'Termination'
                THEN 1 ELSE 0 END
            ) AS RecordedTerminationEvents

        FROM vw_hr_employment_events

        GROUP BY YearMonth
    ),

    months AS (

        SELECT YearMonth FROM vw_hr_monthly_schedule

        UNION
        SELECT YearMonth FROM vw_hr_monthly_attendance

        UNION
        SELECT YearMonth FROM vw_hr_monthly_absence

        UNION
        SELECT YearMonth FROM vw_hr_monthly_overtime

        UNION
        SELECT YearMonth FROM manufacturing

        UNION
        SELECT YearMonth FROM service

        UNION
        SELECT YearMonth FROM events
    )

    SELECT
        m.YearMonth,

        s.RecordedScheduledHours,

        a.RecordedRegularHours,
        a.RecordedOvertimeHours,
        a.RecordedTotalHours,

        b.RecordedAbsenceHours,

        o.RecordedRequestedHours,
        o.RecordedApprovedHours,

        f.ManufacturingAllocatedHours,

        v.ServiceBillableHours,
        v.ServiceNonBillableHours,

        e.RecordedHireEvents,
        e.RecordedTerminationEvents,

        a.IncompleteClockRecords

    FROM months m

    LEFT JOIN vw_hr_monthly_schedule s
        ON m.YearMonth = s.YearMonth

    LEFT JOIN vw_hr_monthly_attendance a
        ON m.YearMonth = a.YearMonth

    LEFT JOIN vw_hr_monthly_absence b
        ON m.YearMonth = b.YearMonth

    LEFT JOIN vw_hr_monthly_overtime o
        ON m.YearMonth = o.YearMonth

    LEFT JOIN manufacturing f
        ON m.YearMonth = f.YearMonth

    LEFT JOIN service v
        ON m.YearMonth = v.YearMonth

    LEFT JOIN events e
        ON m.YearMonth = e.YearMonth;

-- Analytical grain: DiagnosticCode
CREATE VIEW "vw_hr_data_quality" AS
SELECT
        'HR_DQ_001' AS DiagnosticCode,
        'Incomplete clock records' AS Diagnostic,
        COUNT(*) AS AffectedRecords

    FROM vw_hr_time_clock
    WHERE IncompleteClockFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_002',
        'Clock records with odd punch counts',
        COUNT(*)

    FROM vw_hr_punch_reconciliation
    WHERE OddPunchCountFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_003',
        'Clock records without punches',
        COUNT(*)

    FROM vw_hr_punch_reconciliation
    WHERE NoPunchRecordsFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_004',
        'Missing roster references',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'MISSING_REFERENCE'

    UNION ALL

    SELECT
        'HR_DQ_005',
        'Unmatched roster references',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'UNMATCHED_REFERENCE'

    UNION ALL

    SELECT
        'HR_DQ_006',
        'Roster employee mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'EMPLOYEE_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_007',
        'Roster date mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'DATE_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_008',
        'Roster shift mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'SHIFT_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_009',
        'Manufacturing employee-days without clock records',
        COUNT(*)

    FROM vw_hr_labor_reconciliation
    WHERE HasManufacturingRecords = 1
      AND HasClockRecords = 0

    UNION ALL

    SELECT
        'HR_DQ_010',
        'Service employee-days without clock records',
        COUNT(*)

    FROM vw_hr_labor_reconciliation
    WHERE HasServiceRecords = 1
      AND HasClockRecords = 0

    UNION ALL

    SELECT
        'HR_DQ_011',
        'Employee manager references unresolved',
        COUNT(*)

    FROM Employee e

    WHERE NULLIF(TRIM(e.ManagerID), '') IS NOT NULL

      AND NOT EXISTS (

          SELECT 1
          FROM Employee m
          WHERE m.EmployeeID = e.ManagerID
      )

    UNION ALL

    SELECT
        'HR_DQ_012',
        'Positive overtime without exact approval reference',
        COUNT(*)

    FROM vw_hr_time_clock c

    WHERE c.OvertimeHours > 0

      AND NOT EXISTS (

          SELECT 1
          FROM OvertimeApproval a

          WHERE a.OvertimeApprovalID
                = c.RecordedOvertimeApprovalID
      );

