"""
report.py — Generate a tiered HTML report from experiment results.

Usage:
    python src/report.py

Reads:
    results/experiment_results.json   (produced by notebooks/03_analysis.ipynb)
    config/experiment.yaml

Writes:
    results/report.html

The report has two sections:
    1. Executive Summary — plain English, for stakeholders.
    2. Statistical Detail — full numbers, for analysts.
"""

import base64
import io
import json
from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import yaml

matplotlib.use("Agg")  # non-interactive backend — safe for script usage


# ── Chart ──────────────────────────────────────────────────────────────────


def _make_chart(results: dict) -> str:
    """Return a base64-encoded PNG of conversion rates with 95% CI error bars."""
    fig, ax = plt.subplots(figsize=(7, 4.5))

    groups = ["Control", "Variant"]
    rates = [results["rate_control"], results["rate_variant"]]
    ci_lower = [results["ci_control"][0], results["ci_variant"][0]]
    ci_upper = [results["ci_control"][1], results["ci_variant"][1]]

    err_down = [r - lo for r, lo in zip(rates, ci_lower)]
    err_up = [hi - r for r, hi in zip(rates, ci_upper)]

    variant_color = "#70AD47" if results["direction"] != "negative" else "#E05C5C"
    colors = ["#5B9BD5", variant_color]

    bars = ax.bar(
        groups,
        [r * 100 for r in rates],
        color=colors,
        width=0.4,
        yerr=[[e * 100 for e in err_down], [e * 100 for e in err_up]],
        capsize=7,
        error_kw={"linewidth": 1.8, "ecolor": "#444"},
        zorder=3,
    )

    for bar, rate in zip(bars, rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(err_up) * 100 + 0.4,
            f"{rate:.2%}",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=12,
        )

    ax.set_ylabel("Conversion Rate (%)", fontsize=11)
    ax.set_title("Conversion Rates with 95% Confidence Intervals", fontsize=12, fontweight="bold", pad=14)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.1f}%"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_ylim(0, max(r * 100 for r in rates) * 1.45)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4, zorder=0)
    ax.set_axisbelow(True)

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return img_b64


# ── Verdict ─────────────────────────────────────────────────────────────────


def _build_verdict(results: dict, config: dict) -> dict:
    """Return plain-English verdict text and styling info."""
    sig = results["significant"]
    direction = results["direction"]
    abs_lift = results["absolute_lift"]
    rel_lift = results["relative_lift"]
    alpha = results["alpha"]
    confidence = (1 - alpha) * 100

    if sig and direction == "positive":
        return {
            "icon": "✅",
            "headline": "The variant won.",
            "color": "#1E6E38",
            "bg": "#E6F4EA",
            "border": "#4CAF70",
            "detail": (
                f"The variant produced a statistically significant improvement. "
                f"Conversion rate increased by <strong>{abs_lift:+.2%}</strong> "
                f"({rel_lift:+.1%} relative lift) compared to control. "
                f"You can be {confidence:.0f}% confident this result is not due to chance."
            ),
            "recommendation": "Recommend shipping the variant.",
        }
    elif sig and direction == "negative":
        return {
            "icon": "❌",
            "headline": "The variant lost.",
            "color": "#9B1C1C",
            "bg": "#FDECEA",
            "border": "#E05C5C",
            "detail": (
                f"The variant produced a statistically significant decline. "
                f"Conversion rate changed by <strong>{abs_lift:+.2%}</strong> "
                f"({rel_lift:+.1%} relative lift) compared to control. "
                f"This result is unlikely to be due to chance."
            ),
            "recommendation": "Do not ship the variant. Keep the control.",
        }
    else:
        return {
            "icon": "⚖️",
            "headline": "No significant difference detected.",
            "color": "#444444",
            "bg": "#F5F5F5",
            "border": "#BBBBBB",
            "detail": (
                f"The observed difference (<strong>{abs_lift:+.2%}</strong> absolute, "
                f"{rel_lift:+.1%} relative) was not statistically significant "
                f"(p = {results['p_value']:.4f}). "
                "We cannot confidently say the variant is better or worse than control."
            ),
            "recommendation": (
                "Consider running the experiment longer to accumulate more data, "
                "or accept the null result and move on."
            ),
        }


# ── HTML template ───────────────────────────────────────────────────────────


def _render_html(results: dict, srm: dict, config: dict, chart_b64: str) -> str:
    exp = config.get("experiment", {})
    verdict = _build_verdict(results, config)
    generated_at = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    srm_class = "srm-pass" if srm["passed"] else "srm-fail"
    srm_icon = "✅" if srm["passed"] else "⚠️"
    sig_badge_class = "badge-sig" if results["significant"] else "badge-insig"
    sig_label = "Significant" if results["significant"] else "Not significant"
    p_cmp = "<" if results["significant"] else "≥"
    lift_color = "#1E6E38" if results["absolute_lift"] >= 0 else "#9B1C1C"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>A/B Test Report — {exp.get('name', 'Experiment')}</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: #1a1a1a; background: #f0f2f5; line-height: 1.5; }}
    .container {{ max-width: 880px; margin: 40px auto; padding: 0 20px 80px; }}
    h1 {{ font-size: 26px; font-weight: 700; margin-bottom: 4px; }}
    .meta {{ color: #666; font-size: 14px; margin-bottom: 36px; }}
    h2 {{ font-size: 18px; font-weight: 700; margin: 36px 0 6px;
          padding-bottom: 8px; border-bottom: 2px solid #ddd; color: #222; }}
    .section-note {{ font-size: 13px; color: #777; margin-bottom: 16px; }}
    /* Verdict */
    .verdict-box {{ border-radius: 10px; padding: 22px 26px; margin-bottom: 20px;
                    background: {verdict['bg']}; border-left: 5px solid {verdict['border']}; }}
    .verdict-headline {{ font-size: 20px; font-weight: 700; color: {verdict['color']};
                         margin-bottom: 10px; }}
    .verdict-detail {{ font-size: 15px; color: #333; margin-bottom: 12px; }}
    .verdict-rec {{ font-size: 14px; font-weight: 600; color: {verdict['color']}; }}
    /* Stat cards */
    .stats-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 20px; }}
    .stat-card {{ background: white; border-radius: 8px; padding: 18px 20px;
                  box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
    .stat-label {{ font-size: 11px; color: #888; text-transform: uppercase;
                   letter-spacing: 0.06em; margin-bottom: 6px; }}
    .stat-value {{ font-size: 26px; font-weight: 700; }}
    .stat-sub {{ font-size: 12px; color: #777; margin-top: 4px; }}
    /* Chart */
    .chart-wrap {{ background: white; border-radius: 8px; padding: 20px;
                   box-shadow: 0 1px 4px rgba(0,0,0,0.08); text-align: center;
                   margin-bottom: 20px; }}
    .chart-wrap img {{ max-width: 100%; height: auto; }}
    /* SRM banner */
    .srm-banner {{ border-radius: 8px; padding: 13px 17px; margin-bottom: 20px;
                   font-size: 14px; line-height: 1.55; }}
    .srm-pass {{ background: #E6F4EA; color: #1E6E38; border: 1px solid #A8D5B0; }}
    .srm-fail {{ background: #FDECEA; color: #9B1C1C; border: 1px solid #F5C6CB; }}
    /* Tables */
    .card {{ background: white; border-radius: 8px; overflow: hidden;
             box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 20px; }}
    .card-title {{ padding: 12px 16px; font-size: 13px; font-weight: 600;
                   background: #f7f7f7; border-bottom: 1px solid #eee; color: #444; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ text-align: left; padding: 10px 16px; font-size: 13px; font-weight: 600;
          color: #555; background: #fafafa; border-bottom: 1px solid #eee; }}
    td {{ padding: 10px 16px; font-size: 14px; border-top: 1px solid #f2f2f2; }}
    tr:hover td {{ background: #fafafa; }}
    .badge {{ display: inline-block; padding: 2px 10px; border-radius: 12px;
              font-size: 12px; font-weight: 600; }}
    .badge-sig {{ background: #E8F0FE; color: #1967D2; }}
    .badge-insig {{ background: #F5F5F5; color: #555; border: 1px solid #ddd; }}
    .footer {{ text-align: center; font-size: 12px; color: #bbb; margin-top: 60px; }}
    @media (max-width: 600px) {{ .stats-grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
<div class="container">

  <h1>A/B Test Report</h1>
  <p class="meta">
    <strong>{exp.get('name', 'Experiment')}</strong>
    {f"&nbsp;·&nbsp; {exp.get('description', '')}" if exp.get('description') else ""}
    &nbsp;·&nbsp; Generated {generated_at}
  </p>

  <!-- ════════════════════════════════════════
       SECTION 1 — EXECUTIVE SUMMARY
       ════════════════════════════════════════ -->
  <h2>Executive Summary</h2>
  <p class="section-note">Written for non-technical stakeholders. No stats jargon.</p>

  <div class="verdict-box">
    <div class="verdict-headline">{verdict['icon']} {verdict['headline']}</div>
    <div class="verdict-detail">{verdict['detail']}</div>
    <div class="verdict-rec">Recommendation: {verdict['recommendation']}</div>
  </div>

  <div class="stats-grid">
    <div class="stat-card">
      <div class="stat-label">Control Conversion Rate</div>
      <div class="stat-value">{results['rate_control']:.2%}</div>
      <div class="stat-sub">{results['conversions_control']:,} of {results['n_control']:,} users converted</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Variant Conversion Rate</div>
      <div class="stat-value">{results['rate_variant']:.2%}</div>
      <div class="stat-sub">{results['conversions_variant']:,} of {results['n_variant']:,} users converted</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Relative Lift</div>
      <div class="stat-value" style="color:{lift_color}">{results['relative_lift']:+.1%}</div>
      <div class="stat-sub">Percentage change vs. control baseline</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Absolute Lift</div>
      <div class="stat-value" style="color:{lift_color}">{results['absolute_lift']:+.2%}</div>
      <div class="stat-sub">Percentage-point change</div>
    </div>
  </div>

  <div class="chart-wrap">
    <img src="data:image/png;base64,{chart_b64}" alt="Conversion rate comparison" />
  </div>

  <!-- ════════════════════════════════════════
       SECTION 2 — STATISTICAL DETAIL
       ════════════════════════════════════════ -->
  <h2>Statistical Detail</h2>
  <p class="section-note">Full test parameters and intermediate values for analysts.</p>

  <p style="font-weight:600; font-size:14px; margin-bottom:8px;">Sample Ratio Mismatch (SRM) Check</p>
  <div class="srm-banner {srm_class}">
    {srm_icon} {srm['message']}
  </div>

  <div class="card">
    <div class="card-title">Test Parameters</div>
    <table>
      <tr><th>Parameter</th><th>Value</th><th>What it means</th></tr>
      <tr>
        <td>Test type</td>
        <td>Two-proportion z-test (two-tailed)</td>
        <td>Standard for binary conversion metrics</td>
      </tr>
      <tr>
        <td>Significance level (α)</td>
        <td>{results['alpha']}</td>
        <td>Max acceptable probability of a false positive</td>
      </tr>
      <tr>
        <td>Result</td>
        <td><span class="badge {sig_badge_class}">{sig_label}</span></td>
        <td>p {p_cmp} α</td>
      </tr>
    </table>
  </div>

  <div class="card">
    <div class="card-title">Detailed Results</div>
    <table>
      <tr><th>Metric</th><th>Control</th><th>Variant</th></tr>
      <tr>
        <td>Users (n)</td>
        <td>{results['n_control']:,}</td>
        <td>{results['n_variant']:,}</td>
      </tr>
      <tr>
        <td>Conversions</td>
        <td>{results['conversions_control']:,}</td>
        <td>{results['conversions_variant']:,}</td>
      </tr>
      <tr>
        <td>Conversion rate</td>
        <td>{results['rate_control']:.4%}</td>
        <td>{results['rate_variant']:.4%}</td>
      </tr>
      <tr>
        <td>95% Confidence interval</td>
        <td>[{results['ci_control'][0]:.4%}, {results['ci_control'][1]:.4%}]</td>
        <td>[{results['ci_variant'][0]:.4%}, {results['ci_variant'][1]:.4%}]</td>
      </tr>
      <tr>
        <td>Absolute lift</td>
        <td colspan="2">
          {results['absolute_lift']:+.4%}
          &nbsp;&nbsp;<small style="color:#777">
            95% CI: [{results['ci_diff'][0]:+.4%}, {results['ci_diff'][1]:+.4%}]
          </small>
        </td>
      </tr>
      <tr><td>Relative lift</td><td colspan="2">{results['relative_lift']:+.2%}</td></tr>
      <tr><td>Z-statistic</td><td colspan="2">{results['z_stat']:.4f}</td></tr>
      <tr><td>P-value</td><td colspan="2">{results['p_value']:.6f}</td></tr>
    </table>
  </div>

  <div class="footer">
    Generated by ab-testing-template &nbsp;·&nbsp; {generated_at}
  </div>

</div>
</body>
</html>"""


# ── Entry point ──────────────────────────────────────────────────────────────


def generate_report(
    results_path: str = "results/experiment_results.json",
    config_path: str = "config/experiment.yaml",
    output_path: str = "results/report.html",
) -> str:
    """
    Generate the HTML report.

    Run after notebooks/03_analysis.ipynb has saved experiment_results.json.
    """
    results_path = Path(results_path)
    config_path = Path(config_path)
    output_path = Path(output_path)

    if not results_path.exists():
        raise FileNotFoundError(
            f"Results file not found at '{results_path}'. "
            "Complete notebooks/03_analysis.ipynb first."
        )

    with open(results_path) as f:
        data = json.load(f)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    results = data["test_results"]
    srm = data["srm_check"]

    chart_b64 = _make_chart(results)
    html = _render_html(results, srm, config, chart_b64)

    output_path.parent.mkdir(exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Report written to: {output_path}")
    return str(output_path)


if __name__ == "__main__":
    generate_report()
