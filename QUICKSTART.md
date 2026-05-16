# Quick Start — 5 Steps to Your First A/B Test

## Prerequisites

```bash
pip install -r requirements.txt
```

---

## Step 1 — Configure your experiment

Open [`config/experiment.yaml`](config/experiment.yaml) and fill in:

```yaml
experiment:
  name: "my-experiment"
  description: "What am I testing and why"
  baseline_conversion_rate: 0.10   # current conversion rate
  minimum_detectable_effect: 0.02  # smallest lift worth acting on
```

Leave `alpha: 0.05` and `power: 0.80` as-is unless you have a reason to change them.

---

## Step 2 — Run sample size analysis (before the experiment)

Open and run **`notebooks/01_experiment_design.ipynb`**.

This tells you how many users you need and how long to run the experiment.
**Do not skip this step.**

---

## Step 3 — Get your data

**Option A — Use sample data (learning / testing):**
```bash
python data/sample/generate_sample_data.py
```
Then set `data_path: data/sample/sample_experiment.csv` in the config.

**Option B — Your real data (CSV):**
Place your file in `data/raw/` and update `data_path` in the config.

**Option C — SQL Server:**
Set `data_source: mssql` in the config and fill in the connection details.
See [`sql/01_experiment_assignment.sql`](sql/01_experiment_assignment.sql) to pull data.

---

## Step 4 — Validate and analyse

Run notebooks in order:
1. **`02_data_validation.ipynb`** — data quality + SRM check
2. **`03_analysis.ipynb`** — statistical test + results JSON

---

## Step 5 — Generate the report

```bash
python src/report.py
```

Open **`results/report.html`** in your browser and share it.

---

## SQL-first?

If you prefer to work entirely in SQL, see [`sql/README.md`](sql/README.md).
