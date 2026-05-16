"""
stats.py — Statistical test for A/B experiments with binary conversion metrics.

The test used here is the two-proportion z-test (two-tailed). This is the
industry-standard approach for comparing conversion rates between two groups.

How it works (plain English):
    1. We calculate the conversion rate for control and variant.
    2. We compute how surprising the observed difference would be if the two
       groups were actually identical (the "null hypothesis").
    3. If that difference is surprising enough (p < alpha), we reject the null
       hypothesis and conclude the variant caused a real change.

Key outputs:
    p-value      — Probability of seeing this result (or more extreme) by chance
                   alone, assuming no real difference exists. Lower = more evidence
                   against the null. Does NOT tell you the probability the variant
                   is better.
    Confidence interval — A range that contains the true conversion rate with
                   95% probability (given your data).
    Relative lift  — The percentage change vs. control. The business-facing number.
"""

import numpy as np
from scipy import stats


def run_two_proportion_ztest(
    n_control: int,
    conversions_control: int,
    n_variant: int,
    conversions_variant: int,
    alpha: float = 0.05,
) -> dict:
    """
    Two-proportion z-test (two-tailed) for conversion rate experiments.

    Parameters
    ----------
    n_control : int
        Total users in the control group.
    conversions_control : int
        Number of conversions in the control group.
    n_variant : int
        Total users in the variant group.
    conversions_variant : int
        Number of conversions in the variant group.
    alpha : float
        Significance level. Default 0.05.

    Returns
    -------
    dict with all results needed for reporting and the HTML report generator.
    Keys:
        n_control, n_variant, conversions_control, conversions_variant
        rate_control, rate_variant
        absolute_lift     — rate_variant - rate_control
        relative_lift     — absolute_lift / rate_control
        z_stat            — test statistic
        p_value           — two-tailed p-value
        alpha
        ci_control        — (lower, upper) 95% CI for control rate
        ci_variant        — (lower, upper) 95% CI for variant rate
        ci_diff           — (lower, upper) 95% CI for the difference
        significant       — True if p_value < alpha
        direction         — "positive", "negative", or "neutral"
    """
    rate_control = conversions_control / n_control
    rate_variant = conversions_variant / n_variant

    # Pooled proportion under H0 (no difference between groups)
    rate_pooled = (conversions_control + conversions_variant) / (n_control + n_variant)
    se_pooled = np.sqrt(rate_pooled * (1 - rate_pooled) * (1 / n_control + 1 / n_variant))

    z_stat = (rate_variant - rate_control) / se_pooled
    p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))  # two-tailed

    z_critical = stats.norm.ppf(1 - alpha / 2)

    # Individual CIs
    se_control = np.sqrt(rate_control * (1 - rate_control) / n_control)
    se_variant = np.sqrt(rate_variant * (1 - rate_variant) / n_variant)
    ci_control = (rate_control - z_critical * se_control, rate_control + z_critical * se_control)
    ci_variant = (rate_variant - z_critical * se_variant, rate_variant + z_critical * se_variant)

    # CI on the difference
    se_diff = np.sqrt(
        rate_control * (1 - rate_control) / n_control
        + rate_variant * (1 - rate_variant) / n_variant
    )
    absolute_lift = rate_variant - rate_control
    ci_diff = (absolute_lift - z_critical * se_diff, absolute_lift + z_critical * se_diff)

    relative_lift = absolute_lift / rate_control if rate_control > 0 else 0.0
    significant = bool(p_value < alpha)

    if significant:
        direction = "positive" if absolute_lift > 0 else "negative"
    else:
        direction = "neutral"

    return {
        "n_control": int(n_control),
        "n_variant": int(n_variant),
        "conversions_control": int(conversions_control),
        "conversions_variant": int(conversions_variant),
        "rate_control": float(rate_control),
        "rate_variant": float(rate_variant),
        "absolute_lift": float(absolute_lift),
        "relative_lift": float(relative_lift),
        "z_stat": float(z_stat),
        "p_value": float(p_value),
        "alpha": float(alpha),
        "ci_control": (float(ci_control[0]), float(ci_control[1])),
        "ci_variant": (float(ci_variant[0]), float(ci_variant[1])),
        "ci_diff": (float(ci_diff[0]), float(ci_diff[1])),
        "significant": significant,
        "direction": direction,
    }


def print_results_summary(results: dict) -> None:
    """Print a human-readable results summary to the console."""
    sig_str = "YES — statistically significant" if results["significant"] else "NO — not statistically significant"
    print("=" * 55)
    print("  A/B Test Results")
    print("=" * 55)
    print(f"  {'Group':<20} {'Users':>8}  {'Conversions':>12}  {'Rate':>8}")
    print(f"  {'-'*50}")
    print(f"  {'Control':<20} {results['n_control']:>8,}  {results['conversions_control']:>12,}  {results['rate_control']:>7.2%}")
    print(f"  {'Variant':<20} {results['n_variant']:>8,}  {results['conversions_variant']:>12,}  {results['rate_variant']:>7.2%}")
    print(f"  {'-'*50}")
    print(f"  Absolute lift  : {results['absolute_lift']:+.4%}")
    print(f"  Relative lift  : {results['relative_lift']:+.2%}")
    print(f"  95% CI (diff)  : [{results['ci_diff'][0]:+.4%}, {results['ci_diff'][1]:+.4%}]")
    print(f"  Z-statistic    : {results['z_stat']:.4f}")
    print(f"  P-value        : {results['p_value']:.6f}")
    print(f"  Significant?   : {sig_str}")
    print("=" * 55)
