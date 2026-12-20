-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE
-- Sales and Customer Management
-- View: vw_sales_service_engagement_summary
-- Run ID: 20261210_180456_178447
-- Status: Provisional development
-- Production promotion not authorised

CREATE VIEW "vw_sales_service_engagement_summary" AS
WITH billing AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS BillingLineCount,

                SUM(
                    CAST(BilledHours AS REAL)
                ) AS BilledHours,

                SUM(LineAmountMinor)
                    AS RecordedBillingMinor

            FROM vw_sales_service_billing

            GROUP BY ServiceEngagementID

        ),

        labour AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS TimeEntryCount,

                SUM(
                    CAST(BillableHours AS REAL)
                ) AS RecordedBillableHours,

                SUM(
                    CAST(NonBillableHours AS REAL)
                ) AS RecordedNonBillableHours,

                SUM(ExtendedCostMinor)
                    AS RecordedLabourCostMinor

            FROM vw_sales_service_time

            GROUP BY ServiceEngagementID

        )

        SELECT
            e.*,
        CAST(ROUND(CAST(e."HourlyRate" AS REAL) * 100, 0) AS INTEGER) AS "HourlyRateMinor",

            COALESCE(
                b.BillingLineCount, 0
            ) AS BillingLineCount,

            COALESCE(
                t.TimeEntryCount, 0
            ) AS TimeEntryCount,

            COALESCE(
                b.BilledHours, 0
            ) AS BilledHours,

            COALESCE(
                t.RecordedBillableHours, 0
            ) AS RecordedBillableHours,

            COALESCE(
                t.RecordedNonBillableHours, 0
            ) AS RecordedNonBillableHours,

            COALESCE(
                b.RecordedBillingMinor, 0
            ) AS RecordedBillingMinor,

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS RecordedLabourCostMinor,

            COALESCE(
                b.RecordedBillingMinor, 0
            )

            -

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS DiagnosticLabourContributionMinor,

            'Billing less recorded labour cost only'
                AS ContributionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM ServiceEngagement AS e

        LEFT JOIN billing AS b
          ON e.ServiceEngagementID
           = b.ServiceEngagementID

        LEFT JOIN labour AS t
          ON e.ServiceEngagementID
           = t.ServiceEngagementID;
