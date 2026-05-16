"""
power.py — Sample size and power calculations.

Run these BEFORE your experiment starts to know how many users you need.

Key concepts:
  alpha (α)  — Significance level. The probability of a false positive (seeing
               an effect when there isn't one). Standard: 0.05 (5%).
  power (1-β) — The probability of detecting a real effect if one exists.
               Standard: 0.80 (80%).
  MDE        — Minimum Detectable Effect. The smallest lift you care about.
               Smaller MDE → larger required sample size.
"""

import numpy as np
from scipy import stats


def calculate_sample_size(baseline_rate: float, mde: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """
    Return the required number of users per group.

    Parameters
    ----------
    baseline_rate : float
        Expected conversion rate of the control group (e.g. 0.10 for 10%).
    mde : float
        Minimum detectable effect, as an absolute change in conversion rate
        (e.g. 0.02 means you want to detect a move from 10% → 12%).
    alpha : float
        Significance level. Default 0.05.
    power : float
        Desired statistical power. Default 0.80.

    Returns
    -------
    int
        Sample size required per group (control AND variant each need this many users).
    """
    variant_rate = baseline_rate + mde

    z_alpha = stats.norm.ppf(1 - alpha / 2)  # two-tailed critical value
    z_beta = stats.norm.ppf(power)

    pooled_rate = (baseline_rate + variant_rate) / 2

    numerator = (
        z_alpha * np.sqrt(2 * pooled_rate * (1 - pooled_rate))
        + z_beta * np.sqrt(
            baseline_rate * (1 - baseline_rate) + variant_rate * (1 - variant_rate)
        )
    ) ** 2

    n = numerator / (mde ** 2)
    return int(np.ceil(n))


def calculate_power(baseline_rate: float, mde: float, n: int, alpha: float = 0.05) -> float:
    """
    Return the statistical power for a given sample size.

    Useful for checking: "if we already have X users, what's our power?"

    Parameters
    ----------
    baseline_rate : float
        Expected control conversion rate.
    mde : float
        Effect size to detect (absolute).
    n : int
        Sample size per group.
    alpha : float
        Significance level. Default 0.05.

    Returns
    -------
    float
        Statistical power between 0 and 1.
    """
    variant_rate = baseline_rate + mde
    z_alpha = stats.norm.ppf(1 - alpha / 2)

    pooled_rate = (baseline_rate + variant_rate) / 2
    se_pooled = np.sqrt(2 * pooled_rate * (1 - pooled_rate) / n)
    se_alt = np.sqrt(
        baseline_rate * (1 - baseline_rate) / n
        + variant_rate * (1 - variant_rate) / n
    )

    z = (abs(mde) - z_alpha * se_pooled) / se_alt
    return float(stats.norm.cdf(z))


def calculate_mde(baseline_rate: float, n: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """
    Return the minimum detectable effect given a fixed sample size.

    Useful when you have a hard cap on users and want to know what lift
    you can realistically detect.

    Parameters
    ----------
    baseline_rate : float
        Expected control conversion rate.
    n : int
        Sample size per group.
    alpha : float
        Significance level. Default 0.05.
    power : float
        Desired power. Default 0.80.

    Returns
    -------
    float
        MDE as an absolute percentage-point change.
    """
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)

    p = baseline_rate
    se = np.sqrt(2 * p * (1 - p) / n)
    return float((z_alpha + z_beta) * se)


def print_sample_size_summary(baseline_rate: float, mde: float, alpha: float = 0.05, power: float = 0.80) -> None:
    """Print a human-readable summary of sample size requirements."""
    n = calculate_sample_size(baseline_rate, mde, alpha, power)
    total = n * 2

    print("=" * 50)
    print("  Sample Size Requirements")
    print("=" * 50)
    print(f"  Baseline conversion rate : {baseline_rate:.1%}")
    print(f"  Target conversion rate   : {baseline_rate + mde:.1%}  (+{mde:.1%} MDE)")
    print(f"  Significance level (α)   : {alpha}")
    print(f"  Statistical power        : {power:.0%}")
    print("-" * 50)
    print(f"  Required per group       : {n:,} users")
    print(f"  Total users needed       : {total:,} users")
    print("=" * 50)
