"""
validation.py — Data quality and Sample Ratio Mismatch (SRM) checks.

Run these BEFORE your statistical test. If data quality fails or an SRM is
detected, the experiment results cannot be trusted.

What is an SRM?
    A Sample Ratio Mismatch occurs when the actual traffic split between
    control and variant is significantly different from the intended split.
    Example: you intended a 50/50 split, but 55% ended up in control.
    This is almost always a bug in your assignment logic, and invalidates
    the experiment. It's one of the most common A/B testing mistakes.
"""

import pandas as pd
from scipy import stats


def check_srm(
    n_control: int,
    n_variant: int,
    expected_split: float = 0.5,
    alpha: float = 0.05,
) -> dict:
    """
    Sample Ratio Mismatch check via chi-squared goodness-of-fit test.

    Parameters
    ----------
    n_control : int
        Number of users assigned to the control group.
    n_variant : int
        Number of users assigned to the variant group.
    expected_split : float
        Fraction of traffic expected in control. Default 0.5 (50/50 split).
    alpha : float
        Significance level for the SRM test. Default 0.05.

    Returns
    -------
    dict with keys:
        passed (bool)       — True means no SRM detected, safe to proceed.
        p_value (float)     — p-value from the chi-squared test.
        chi2_stat (float)   — Chi-squared statistic.
        actual_split_control (float)
        actual_split_variant (float)
        message (str)       — Human-readable verdict.
    """
    total = n_control + n_variant
    expected_control = total * expected_split
    expected_variant = total * (1 - expected_split)

    chi2, p_value = stats.chisquare(
        f_obs=[n_control, n_variant],
        f_exp=[expected_control, expected_variant],
    )

    passed = p_value >= alpha
    actual_split = n_control / total

    if passed:
        message = (
            f"SRM check PASSED. "
            f"Actual split: {actual_split:.1%} control / {1 - actual_split:.1%} variant "
            f"(expected {expected_split:.0%}/{1 - expected_split:.0%}). "
            f"p-value: {p_value:.4f}"
        )
    else:
        message = (
            f"SRM check FAILED. "
            f"Actual split: {actual_split:.1%} control / {1 - actual_split:.1%} variant "
            f"(expected {expected_split:.0%}/{1 - expected_split:.0%}). "
            f"p-value: {p_value:.4f}. "
            "Your assignment logic may be broken — do NOT proceed with analysis."
        )

    return {
        "passed": bool(passed),
        "p_value": float(p_value),
        "chi2_stat": float(chi2),
        "actual_split_control": float(actual_split),
        "actual_split_variant": float(1 - actual_split),
        "message": message,
    }


def check_data_quality(
    df: pd.DataFrame,
    user_id_col: str,
    variant_col: str,
    converted_col: str,
    date_col: str = None,
) -> dict:
    """
    Run basic data quality checks on experiment data.

    Checks performed:
    - NULL values in key columns
    - Duplicate user IDs (each user should appear exactly once)
    - Exactly 2 variant groups present
    - Converted column contains only binary values (0/1 or True/False)

    Returns
    -------
    dict with keys:
        passed (bool)       — True if no issues found.
        issues (list[str])  — List of human-readable issue descriptions.
        row_count (int)
        null_counts (dict)
        duplicate_users (int)
        variant_values (list)
    """
    issues = []

    key_cols = [c for c in [user_id_col, variant_col, converted_col, date_col] if c]
    null_counts = df[key_cols].isnull().sum()
    for col, count in null_counts[null_counts > 0].items():
        issues.append(f"NULL values in '{col}': {count:,} rows")

    duplicate_users = int(df[user_id_col].duplicated().sum())
    if duplicate_users > 0:
        issues.append(
            f"Duplicate user IDs: {duplicate_users:,}. "
            "Each user should appear only once — consider deduplicating (keep first/last event)."
        )

    variant_values = sorted(df[variant_col].dropna().unique().tolist())
    if len(variant_values) != 2:
        issues.append(
            f"Expected exactly 2 variant groups, found {len(variant_values)}: {variant_values}"
        )

    converted_values = set(df[converted_col].dropna().unique().tolist())
    if not converted_values.issubset({0, 1, True, False, 0.0, 1.0}):
        issues.append(
            f"Converted column should be binary (0/1). Found unexpected values: {converted_values}"
        )

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "row_count": len(df),
        "null_counts": null_counts.to_dict(),
        "duplicate_users": duplicate_users,
        "variant_values": [str(v) for v in variant_values],
    }
