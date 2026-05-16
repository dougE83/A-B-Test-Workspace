# SQL-First Guide

This folder is a standalone path for analysts who prefer to work primarily in SQL
(MS SQL Server). You can complete the core analysis entirely here without touching Python.

---

## Who is this for?

- Analysts who are comfortable in SQL but less familiar with Python
- Teams where the data lives in SQL Server and extraction is easier done in-database
- Quick sanity checks before running the full Python analysis

---

## The three scripts

| File | What it does |
|---|---|
| `01_experiment_assignment.sql` | Pull your experiment assignment data — who was in control vs variant |
| `02_metric_calculation.sql` | Calculate conversion rates and summary stats per group |
| `03_chi_squared_test.sql` | Run an approximate chi-squared test directly in SQL |

Run them **in order**.

---

## How your data should look

Before running these scripts, your database should have at minimum:

```
experiment_assignments table (or equivalent):
  user_id      — unique user identifier
  variant      — 'control' or 'variant'
  assigned_at  — timestamp of assignment

conversion_events table (or equivalent):
  user_id      — matches assignment table
  converted_at — timestamp of the conversion event
  event_type   — (optional) if you have multiple event types
```

Update the table/column names in each script to match your actual schema.

---

## Limitations of SQL-only analysis

The SQL chi-squared test in `03_chi_squared_test.sql` gives a good approximation
but SQL Server does not have a built-in p-value function for this test.

**Recommendation:** Use SQL to pull and validate the data, then copy the four
numbers (n_control, conversions_control, n_variant, conversions_variant) into
the Python notebooks for the precise p-value and confidence intervals.

---

## Connecting to SQL Server from Python

If you want to use both SQL and Python, set `data_source: mssql` in
`config/experiment.yaml` and the Python notebooks will connect automatically
using Windows Authentication (trusted connection).

Driver required: **ODBC Driver 17 for SQL Server**
Download: https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
