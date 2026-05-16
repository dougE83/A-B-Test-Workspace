/*
  01_experiment_assignment.sql
  ─────────────────────────────────────────────────────────────────
  Pull the final experiment assignment dataset.

  Goal:
    One row per user, showing which group they were in and whether
    they converted. This is the input to the statistical test.

  What to edit:
    - Replace [YourDatabase], [dbo].[experiment_assignments],
      [dbo].[conversion_events] with your actual object names.
    - Adjust the date filter to match your experiment window.
    - Update column names to match your schema.

  Output columns:
    user_id    — unique user identifier
    variant    — 'control' or 'variant'
    converted  — 1 if user converted, 0 if not
    assigned_at — when the user was bucketed into the experiment
*/

USE [YourDatabase];
GO

-- ── Step 1: Get clean experiment assignments ───────────────────────────────
--
-- Important: if a user appears in both groups (possible with some bucketing
-- setups), keep only their FIRST assignment. Seeing both groups invalidates
-- that user's data.

WITH clean_assignments AS (
    SELECT
        user_id,
        variant,
        assigned_at,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY assigned_at ASC
        ) AS rn
    FROM [dbo].[experiment_assignments]
    WHERE
        -- Filter to your experiment name if the table holds multiple experiments
        -- experiment_name = 'my-experiment'
        -- AND
        assigned_at >= '2024-01-01'   -- experiment start date
        AND assigned_at <  '2024-01-15'  -- experiment end date
),

first_assignment AS (
    SELECT user_id, variant, assigned_at
    FROM clean_assignments
    WHERE rn = 1
),

-- ── Step 2: Flag conversions ───────────────────────────────────────────────
--
-- A user "converted" if they had a conversion event AFTER being assigned
-- and BEFORE the experiment ended.

conversions AS (
    SELECT DISTINCT user_id
    FROM [dbo].[conversion_events]
    WHERE
        -- event_type = 'purchase'   -- uncomment if you need to filter event type
        converted_at >= '2024-01-01'
        AND converted_at < '2024-01-15'
)

-- ── Final result set ───────────────────────────────────────────────────────
SELECT
    a.user_id,
    a.variant,
    CASE WHEN c.user_id IS NOT NULL THEN 1 ELSE 0 END AS converted,
    a.assigned_at
FROM first_assignment AS a
LEFT JOIN conversions AS c
    ON a.user_id = c.user_id
ORDER BY a.assigned_at;

/*
  Copy the output to data/raw/experiment_data.csv, or pipe it directly
  into the Python notebooks by setting data_source: mssql in experiment.yaml.
*/
