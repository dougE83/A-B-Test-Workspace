"""
generate_sample_data.py — Create synthetic A/B test data for learning and testing.

This generates a realistic-looking experiment dataset so you can run through
the full analysis flow without needing real data.

Usage:
    python data/sample/generate_sample_data.py

Output:
    data/sample/sample_experiment.csv

What gets generated:
    - Two groups: control and variant
    - Control converts at the baseline rate from your config
    - Variant converts at baseline + MDE (a winning experiment by default)
    - Randomised user IDs and dates spread over a 14-day window
    - Intentional slight noise so results aren't perfectly clean

To simulate a LOSING variant:   set VARIANT_LIFT to a negative value.
To simulate NO difference:      set VARIANT_LIFT to 0.
To simulate an SRM:             set FORCE_SRM to True.
"""

import random
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

# ── Settings ──────────────────────────────────────────────────────────────────

CONFIG_PATH = Path("config/experiment.yaml")
OUTPUT_PATH = Path("data/sample/sample_experiment.csv")
RANDOM_SEED = 42

# Override these to create different scenarios:
VARIANT_LIFT = None   # None = read MDE from config; set a float to override (e.g. -0.01)
FORCE_SRM = False     # Set True to generate a dataset with a Sample Ratio Mismatch

# ── Main ──────────────────────────────────────────────────────────────────────


def main():
    np.random.seed(RANDOM_SEED)
    random.seed(RANDOM_SEED)

    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    exp = config["experiment"]
    cols = exp["columns"]

    baseline_rate = exp["baseline_conversion_rate"]
    mde = exp["minimum_detectable_effect"]
    alpha = exp["alpha"]
    power = exp["power"]
    expected_split = exp.get("expected_split", 0.5)
    control_label = exp["control_label"]
    variant_label = exp["variant_label"]

    # Calculate required sample size so the generated dataset is properly powered
    from sys import path as syspath
    syspath.insert(0, str(Path(__file__).resolve().parents[2]))
    from src.power import calculate_sample_size

    n_per_group = calculate_sample_size(baseline_rate, mde, alpha, power)
    total_n = n_per_group * 2

    print(f"Generating {total_n:,} users ({n_per_group:,} per group)...")
    print(f"Control conversion rate : {baseline_rate:.1%}")

    lift = VARIANT_LIFT if VARIANT_LIFT is not None else mde
    variant_rate = baseline_rate + lift
    print(f"Variant conversion rate : {variant_rate:.1%}  ({lift:+.1%} lift)")

    if FORCE_SRM:
        # Skew the split so control gets ~60% instead of 50%
        n_control = int(total_n * 0.60)
        n_variant = total_n - n_control
        print(f"SRM mode ON — actual split: {n_control/total_n:.0%} / {n_variant/total_n:.0%}")
    else:
        n_control = n_per_group
        n_variant = n_per_group

    # Build user records
    user_ids = random.sample(range(100_000, 999_999), total_n)
    variants = [control_label] * n_control + [variant_label] * n_variant
    random.shuffle(user_ids)  # shuffle so order isn't informative

    converted = []
    for i, variant in enumerate(variants):
        rate = baseline_rate if variant == control_label else variant_rate
        converted.append(int(np.random.random() < rate))

    # Spread events over a 14-day window
    start_date = pd.Timestamp("2024-01-01")
    dates = [start_date + pd.Timedelta(days=random.uniform(0, 13)) for _ in range(total_n)]
    dates = [d.floor("h") for d in dates]  # round to hour

    df = pd.DataFrame({
        cols["user_id"]: user_ids,
        cols["variant"]: variants,
        cols["converted"]: converted,
        cols["date"]: dates,
    })

    # Sort by date so it looks like a real event log
    df = df.sort_values(cols["date"]).reset_index(drop=True)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"\nSaved to: {OUTPUT_PATH}")
    print(f"Rows: {len(df):,}")
    print("\nPreview:")
    print(df.head(5).to_string(index=False))

    actual_control_rate = df[df[cols["variant"]] == control_label][cols["converted"]].mean()
    actual_variant_rate = df[df[cols["variant"]] == variant_label][cols["converted"]].mean()
    print(f"\nActual control rate : {actual_control_rate:.3%}")
    print(f"Actual variant rate : {actual_variant_rate:.3%}")


if __name__ == "__main__":
    main()
