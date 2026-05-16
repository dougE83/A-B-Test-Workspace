/*
  03_chi_squared_test.sql
  ─────────────────────────────────────────────────────────────────
  Approximate chi-squared test for two conversion rates in SQL.

  MS SQL Server does not have a built-in chi-squared p-value function,
  so this script:
    1. Computes the chi-squared statistic manually.
    2. Returns the statistic and critical value at α = 0.05.
    3. Gives a SIGNIFICANT / NOT SIGNIFICANT verdict.

  IMPORTANT: This gives a reliable test statistic and direction, but
  for an exact p-value use the Python notebooks (src/stats.py).
  The critical value hard-coded here (3.841) is for α = 0.05, 1 degree
  of freedom — the standard setting for a two-group A/B test.

  ─────────────────────────────────────────────────────────────────
  HOW TO USE:
    1. Replace the VALUES in the #input CTE with your actual numbers
       from script 02 (or paste directly).
    2. Run the script and read the VERDICT row.
  ─────────────────────────────────────────────────────────────────
*/

USE [YourDatabase];
GO

-- ── Input: paste your numbers here ────────────────────────────────────────
DECLARE @n_control           FLOAT = 5000;   -- total users in control
DECLARE @conv_control        FLOAT = 500;    -- conversions in control
DECLARE @n_variant           FLOAT = 5000;   -- total users in variant
DECLARE @conv_variant        FLOAT = 600;    -- conversions in variant
DECLARE @alpha               FLOAT = 0.05;   -- significance level
DECLARE @chi2_critical       FLOAT = 3.841;  -- critical value for α=0.05, df=1

-- ── Derived values ─────────────────────────────────────────────────────────
DECLARE @rate_control  FLOAT = @conv_control  / @n_control;
DECLARE @rate_variant  FLOAT = @conv_variant  / @n_variant;
DECLARE @rate_pooled   FLOAT = (@conv_control + @conv_variant) / (@n_control + @n_variant);

-- Expected cell counts under null hypothesis (no difference)
DECLARE @E_conv_control   FLOAT = @n_control  * @rate_pooled;
DECLARE @E_noconv_control FLOAT = @n_control  * (1 - @rate_pooled);
DECLARE @E_conv_variant   FLOAT = @n_variant  * @rate_pooled;
DECLARE @E_noconv_variant FLOAT = @n_variant  * (1 - @rate_pooled);

-- Observed non-conversion counts
DECLARE @O_noconv_control FLOAT = @n_control  - @conv_control;
DECLARE @O_noconv_variant FLOAT = @n_variant  - @conv_variant;

-- Chi-squared statistic: sum of (observed - expected)^2 / expected
DECLARE @chi2 FLOAT =
    POWER(@conv_control   - @E_conv_control,   2) / @E_conv_control
  + POWER(@O_noconv_control - @E_noconv_control, 2) / @E_noconv_control
  + POWER(@conv_variant   - @E_conv_variant,   2) / @E_conv_variant
  + POWER(@O_noconv_variant - @E_noconv_variant, 2) / @E_noconv_variant;

-- Absolute and relative lift
DECLARE @abs_lift  FLOAT = @rate_variant - @rate_control;
DECLARE @rel_lift  FLOAT = CASE WHEN @rate_control > 0
                                THEN @abs_lift / @rate_control
                                ELSE NULL END;

-- ── Results ────────────────────────────────────────────────────────────────
SELECT
    @n_control                      AS n_control,
    @conv_control                   AS conversions_control,
    ROUND(@rate_control * 100, 4)   AS rate_control_pct,

    @n_variant                      AS n_variant,
    @conv_variant                   AS conversions_variant,
    ROUND(@rate_variant * 100, 4)   AS rate_variant_pct,

    ROUND(@abs_lift * 100, 4)       AS absolute_lift_pct,
    ROUND(@rel_lift * 100, 2)       AS relative_lift_pct,

    ROUND(@chi2, 6)                 AS chi2_statistic,
    @chi2_critical                  AS chi2_critical_value,
    @alpha                          AS alpha,

    CASE
        WHEN @chi2 > @chi2_critical
            AND @rate_variant > @rate_control
        THEN 'SIGNIFICANT — Variant WON (positive lift)'

        WHEN @chi2 > @chi2_critical
            AND @rate_variant < @rate_control
        THEN 'SIGNIFICANT — Variant LOST (negative lift)'

        WHEN @chi2 > @chi2_critical
        THEN 'SIGNIFICANT — no directional change'

        ELSE 'NOT SIGNIFICANT — no reliable difference detected'
    END AS verdict,

    'For exact p-value, use Python: src/stats.py' AS note;

/*
  ── Interpreting the output ──────────────────────────────────────

  chi2_statistic > chi2_critical_value  →  result is statistically significant
  chi2_statistic ≤ chi2_critical_value  →  result is NOT significant

  The chi-squared critical value for common significance levels (df=1):
    α = 0.10  →  2.706
    α = 0.05  →  3.841  (default above)
    α = 0.01  →  6.635
    α = 0.001 → 10.828

  For the exact p-value, take these four numbers to Python:
    n_control, conversions_control, n_variant, conversions_variant

  Then run:
    from src.stats import run_two_proportion_ztest
    results = run_two_proportion_ztest(n_control, conv_control, n_variant, conv_variant)
    print(results['p_value'])
*/
