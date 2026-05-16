# A/B Testing Template

A reusable, opinionated template for running A/B tests on conversion rate metrics.
Designed for analysts and data engineers — works with Python notebooks or pure SQL.

**New to A/B testing?** Start with the [learning guide](#learning-guide) below.
**Ready to run a test?** Jump to [Quick Start](QUICKSTART.md).

---

## What's included

```
ab-testing-template/
├── config/
│   └── experiment.yaml          # One file to configure your experiment
├── data/
│   ├── raw/                     # Your data goes here (gitignored)
│   └── sample/
│       └── generate_sample_data.py   # Synthetic data generator for learning
├── notebooks/
│   ├── 01_experiment_design.ipynb   # Pre-test: sample size + power analysis
│   ├── 02_data_validation.ipynb     # SRM check + data quality
│   ├── 03_analysis.ipynb            # Statistical test
│   └── 04_results_summary.ipynb     # Report generation
├── src/
│   ├── power.py                 # Sample size calculator
│   ├── validation.py            # SRM + data quality checks
│   ├── stats.py                 # Two-proportion z-test
│   └── report.py                # HTML report generator
├── sql/
│   ├── README.md                # SQL-first guide
│   ├── 01_experiment_assignment.sql
│   ├── 02_metric_calculation.sql
│   └── 03_chi_squared_test.sql
└── results/                     # Reports land here (gitignored)
```

---

## Workflow overview

```
Before experiment         During          After experiment
─────────────────         ──────          ────────────────
01_experiment_design  →   [collect data]  →  02_data_validation
  (how many users?)                            (SRM + quality)
                                                   ↓
                                           03_analysis
                                           (run the test)
                                                   ↓
                                           python src/report.py
                                           (generate HTML report)
```

---

## Learning Guide

If you're new to A/B testing, this section explains the key concepts behind
every step in the workflow.

### What is an A/B test?

An A/B test (also called a controlled experiment or split test) is a method
of comparing two versions of something — a webpage, an email, a product feature —
to determine which performs better on a specific metric.

Users are randomly split into two groups:
- **Control** — sees the current version (the "A")
- **Variant** — sees the new version (the "B")

By measuring each group's conversion rate and applying a statistical test,
we can determine whether the difference is real or just due to random chance.

### Why not just look at the numbers?

Suppose your variant converts at 12% vs. control's 10%. Looks like a win, right?
Maybe. But:
- If each group only had 100 users, that difference could easily be random noise.
- If one group accidentally got more high-intent users, the split isn't fair.
- If you check the results every day and stop when they look good, you've
  introduced bias.

Statistical testing accounts for all of this.

---

### Key concepts

#### Significance level (α)
The probability of a false positive — concluding the variant won when it actually
didn't. Standard setting is **α = 0.05** (5%).

Think of it as: "I'm willing to accept a 1-in-20 chance of being fooled by random noise."

Lowering α (e.g. to 0.01) makes you more conservative but requires more data.

#### Statistical power
The probability of detecting a real effect when one actually exists. Standard: **80%**.

Power of 80% means: if the variant really is better by your MDE, you'll detect it
80% of the time. The other 20% of the time, you'll miss it (false negative).
Higher power = more data needed.

#### P-value
The probability of observing a difference this large (or larger) if there were
actually no difference between control and variant.

- **p < α**: Result is statistically significant. The difference is unlikely to be
  due to chance. Make a decision.
- **p ≥ α**: Result is not statistically significant. The data doesn't give us
  enough evidence to conclude the variant changed anything.

**Common misconception:** p-value is NOT the probability that the variant is better.
It's the probability of the observed data given the null hypothesis.

#### Minimum Detectable Effect (MDE)
The smallest improvement that would be worth acting on. This is a **business decision**,
not a statistical one.

Example: if your conversion rate is 10%, would a 0.5% lift (to 10.5%) change what you ship?
If not, your MDE should be larger. A smaller MDE requires a larger sample size.

#### Sample Ratio Mismatch (SRM)
One of the most common A/B testing mistakes. An SRM occurs when the actual traffic
split between groups differs significantly from the intended split.

Example: you intended 50/50, but 60% of users ended up in control. This almost
always indicates a bug in the experiment assignment logic and **invalidates the results**.

This template automatically checks for SRM before running any test.

---

### The test used: Two-proportion z-test

For binary conversion metrics (converted: yes/no), the standard test is the
**two-proportion z-test**. It asks: "Is the difference between these two proportions
statistically distinguishable from zero?"

The math:
1. Calculate conversion rates for each group (conversions / users)
2. Calculate a pooled rate under the null hypothesis (no difference)
3. Compute how many standard deviations apart the two rates are (z-statistic)
4. Convert that to a p-value using the standard normal distribution

This is equivalent to a chi-squared test with 1 degree of freedom for large samples.

---

### When to stop an experiment

**Stop at the pre-determined sample size** — not when the result first crosses p < 0.05.

Stopping early when results look good (called "peeking") inflates the false positive rate.
Run `01_experiment_design.ipynb` before the experiment to calculate the required sample size,
and commit to stopping there.

---

## Data format

Your input data should have one row per user:

| Column | Type | Description |
|---|---|---|
| `user_id` | string/int | Unique user identifier |
| `variant` | string | `'control'` or `'variant'` |
| `converted` | int | `1` if the user converted, `0` if not |
| `date` | datetime | (optional) When the user was assigned |

Column names are configurable in `config/experiment.yaml`.

---

## SQL Server users

See [`sql/README.md`](sql/README.md) for a standalone SQL-based analysis path.
The SQL scripts are written for MS SQL Server and cover assignment pulls,
metric calculation, and an approximate chi-squared test.

---

## Dependencies

```
numpy, pandas, scipy, matplotlib, pyyaml, pyodbc, jupyter
```

Install: `pip install -r requirements.txt`

SQL Server connection requires: **ODBC Driver 17 for SQL Server**

---

## Starting a new experiment

1. Duplicate or update `config/experiment.yaml` with the new experiment's parameters.
2. Clear out `data/raw/` (or point to a new data file).
3. Run notebooks 01 → 04 in order.
4. Archive the `results/report.html` with a meaningful filename.
