/*
  02_metric_calculation.sql
  ─────────────────────────────────────────────────────────────────
  Calculate summary statistics per group.

  Run this after 01_experiment_assignment.sql to get a clear picture
  of the conversion rates before running the statistical test.

  Prereq: the CTE or temp table from script 01 should be available,
  or substitute the table/subquery that holds your assignment + conversion data.
*/

USE [YourDatabase];
GO

-- ── Option A: Run directly against the assignment table ───────────────────
--   (Replace the subquery with your actual table/view from script 01)

WITH experiment_data AS (
    -- Paste or reference the query from 01_experiment_assignment.sql here.
    -- For example, if you saved results to a temp table:
    --   SELECT * FROM #experiment_results
    --
    -- Or re-run the assignment logic inline:
    SELECT
        a.user_id,
        a.variant,
        CASE WHEN c.user_id IS NOT NULL THEN 1 ELSE 0 END AS converted
    FROM [dbo].[experiment_assignments] a
    LEFT JOIN [dbo].[conversion_events] c
        ON a.user_id = c.user_id
    WHERE a.assigned_at >= '2024-01-01'
      AND a.assigned_at <  '2024-01-15'
)

-- ── Summary stats per group ────────────────────────────────────────────────
SELECT
    variant,
    COUNT(*)                                        AS total_users,
    SUM(converted)                                  AS conversions,
    CAST(SUM(converted) AS FLOAT) / COUNT(*)        AS conversion_rate,
    CAST(SUM(converted) AS FLOAT) / COUNT(*) * 100  AS conversion_rate_pct

FROM experiment_data
GROUP BY variant
ORDER BY variant;

/*
  Expected output shape:
  ┌──────────┬─────────────┬─────────────┬──────────────────┬────────────────────┐
  │ variant  │ total_users │ conversions │ conversion_rate  │ conversion_rate_pct│
  ├──────────┼─────────────┼─────────────┼──────────────────┼────────────────────┤
  │ control  │       5,000 │         500 │           0.1000 │            10.0000 │
  │ variant  │       5,000 │         600 │           0.1200 │            12.0000 │
  └──────────┴─────────────┴─────────────┴──────────────────┴────────────────────┘

  Take the four numbers (total_users and conversions for each group) into
  the Python analysis for the precise p-value and confidence intervals.
*/


-- ── SRM check in SQL ───────────────────────────────────────────────────────
--
-- Quick sanity check: is the split close to 50/50?
-- A large deviation suggests a bucketing bug.

WITH experiment_data AS (
    SELECT
        a.user_id,
        a.variant,
        CASE WHEN c.user_id IS NOT NULL THEN 1 ELSE 0 END AS converted
    FROM [dbo].[experiment_assignments] a
    LEFT JOIN [dbo].[conversion_events] c
        ON a.user_id = c.user_id
    WHERE a.assigned_at >= '2024-01-01'
      AND a.assigned_at <  '2024-01-15'
),

totals AS (
    SELECT
        variant,
        COUNT(*) AS n,
        SUM(COUNT(*)) OVER () AS grand_total
    FROM experiment_data
    GROUP BY variant
)

SELECT
    variant,
    n                                               AS actual_users,
    grand_total / 2                                 AS expected_users_50_50,
    CAST(n AS FLOAT) / grand_total                  AS actual_pct,
    ABS(CAST(n AS FLOAT) / grand_total - 0.5)       AS deviation_from_50pct,
    CASE
        WHEN ABS(CAST(n AS FLOAT) / grand_total - 0.5) > 0.03
        THEN '⚠ Possible SRM — investigate!'
        ELSE '✅ Split looks reasonable'
    END AS srm_flag
FROM totals;

/*
  Note: this is a rough flag, not a formal statistical test.
  For a precise SRM p-value use the Python check_srm() function.
*/
