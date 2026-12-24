
"""
Zippto Night Owl
Corporate Report Visualization Pipeline
"""

from pathlib import Path
import json

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
OUTPUT = REPORTS / "figures"

OUTPUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0B1220"
INDIGO = "#6366F1"
GREEN = "#059669"
RED = "#DC2626"
SLATE = "#64748B"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelcolor": NAVY,
    "axes.edgecolor": GRID,
    "text.color": NAVY,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
})


def load(name):
    return pd.read_csv(REPORTS / name)


def create_chart(title, ylabel=None):

    fig, ax = plt.subplots(figsize=(10, 4.8))

    ax.set_title(title, loc="left", pad=18)

    if ylabel:
        ax.set_ylabel(ylabel)

    ax.grid(axis="y", color=GRID, alpha=0.7)

    return fig, ax


def save(fig, filename):

    fig.tight_layout(pad=2)

    path = OUTPUT / filename

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"CREATED: {filename}")


def waterfall(labels, values, title, ylabel, filename):

    fig, ax = create_chart(title, ylabel)

    running = 0

    for i, value in enumerate(values):

        is_total = i == len(values) - 1

        if is_total:
            bottom = min(0, value)
            height = abs(value)
            color = GREEN if value >= 0 else RED

        else:
            next_value = running + value
            bottom = min(running, next_value)
            height = abs(value)

            color = (
                INDIGO if i == 0
                else RED if value < 0
                else GREEN
            )

            running = next_value

        ax.bar(
            i,
            height,
            bottom=bottom,
            color=color,
            width=0.65
        )

        label = f"{value:,.2f}"

        ax.annotate(
            label,
            (i, bottom + height),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            fontweight="bold"
        )

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=9)

    ax.axhline(0, color=NAVY, linewidth=0.8)
    ax.margins(y=0.20)

    save(fig, filename)


# -------------------------------------------------
# CHART 1: DATA CLEANING WATERFALL
# -------------------------------------------------

with (REPORTS / "cleaning_summary.json").open() as file:
    quality = json.load(file)

labels = [
    "Raw rows",
    "Exact\nduplicates",
    "Logical\nduplicates",
    "Test\norders",
    "Cancelled",
    "Refund\nrecords",
    "Delivered"
]

values = [
    quality["raw_rows"] / 1000,
    -quality["exact_duplicates_removed"] / 1000,
    -quality["logical_duplicates_removed"] / 1000,
    -quality["test_orders_removed"] / 1000,
    -quality["cancelled_orders"] / 1000,
    -quality["refund_rows_reconciled"] / 1000,
    quality["delivered_orders"] / 1000
]

assert np.isclose(sum(values[:-1]), values[-1])

waterfall(
    labels,
    values,
    "Transaction reconciliation",
    "Transaction rows (thousands)",
    "01_data_cleaning.png"
)


# -------------------------------------------------
# CHART 2: DAY VS NIGHT PROFITABILITY
# -------------------------------------------------

economics = load("unit_economics_day_vs_night.csv")

economics = economics.set_index(
    "hour_band"
).loc[["Day", "Night"]].reset_index()

fig, ax = create_chart(
    "Day versus night contribution margin",
    "Contribution margin per order (INR)"
)

bars = ax.bar(
    economics["hour_band"],
    economics["margin_per_order"],
    color=[GREEN, RED],
    width=0.45
)

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=5,
    fontweight="bold"
)

ax.axhline(0, color=NAVY, linewidth=0.8)
ax.margins(y=0.25)

save(fig, "02_day_night_profitability.png")


# -------------------------------------------------
# CHART 3: CITY PROFITABILITY
# -------------------------------------------------

cities = load("night_city_profitability.csv")

cities = cities.sort_values("margin_per_order")

fig, ax = create_chart(
    "Night delivery profitability by city"
)

bars = ax.barh(
    cities["city"],
    cities["margin_per_order"],
    color=[
        RED if value < 0 else GREEN
        for value in cities["margin_per_order"]
    ],
    height=0.55
)

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=5,
    fontweight="bold"
)

ax.set_xlabel("Contribution margin per order (INR)")
ax.axvline(0, color=NAVY, linewidth=0.8)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID)

ax.margins(x=0.25)

save(fig, "03_city_profitability.png")


# -------------------------------------------------
# CHART 4: NIGHT REVENUE TO MARGIN
# -------------------------------------------------

night = economics.loc[
    economics["hour_band"].eq("Night")
].iloc[0]

labels = [
    "Net revenue",
    "Rider cost",
    "Packaging",
    "Store cost",
    "Contribution\nmargin"
]

values = [
    night["net_revenue"] / 100000,
    -night["rider_cost"] / 100000,
    -night["packaging_cost"] / 100000,
    -night["store_cost"] / 100000,
    night["contribution_margin"] / 100000
]

assert np.isclose(
    sum(values[:-1]),
    values[-1],
    atol=0.00001
)

waterfall(
    labels,
    values,
    "Night delivery revenue-to-margin bridge",
    "Amount (INR lakh)",
    "04_night_margin_waterfall.png"
)


# -------------------------------------------------
# CHART 5: EXPERIMENT NOVELTY EFFECT
# -------------------------------------------------

weekly = load("experiment_weekly_effect.csv")

weekly = weekly.sort_values("launch_week")

fig, ax = create_chart(
    "Free-delivery uplift weakens over time",
    "Night orders per user: relative lift (%)"
)

ax.plot(
    weekly["launch_week"],
    weekly["relative_lift_pct"],
    color=INDIGO,
    marker="o",
    linewidth=2.5,
    markersize=7
)

for _, row in weekly.iterrows():

    ax.annotate(
        f'{row["relative_lift_pct"]:.1f}%',
        (
            row["launch_week"],
            row["relative_lift_pct"]
        ),
        xytext=(0, 10),
        textcoords="offset points",
        ha="center",
        fontsize=9
    )

ax.set_xticks(weekly["launch_week"])
ax.set_xlabel("Launch week")
ax.axhline(0, color=SLATE, linestyle="--")
ax.margins(y=0.25)

save(fig, "05_experiment_novelty.png")


# -------------------------------------------------
# CHART 6: FINANCIAL CONFIDENCE INTERVALS
# -------------------------------------------------

tests = load("experiment_statistical_tests.csv")

metric_labels = {
    "night_variable_margin": "Night variable margin",
    "night_margin": "Night allocated margin",
    "day_margin": "Day contribution margin",
    "total_margin": "Total allocated margin"
}

financial = tests[
    tests["metric"].isin(metric_labels)
].copy()

assert len(financial) == 4

financial["label"] = financial["metric"].map(
    metric_labels
)

fig, ax = create_chart(
    "Financial impact of free delivery"
)

for i, (_, row) in enumerate(financial.iterrows()):

    effect = row["absolute_effect"]

    errors = [
        [effect - row["ci_lower"]],
        [row["ci_upper"] - effect]
    ]

    significant = str(
        row["significant_after_holm"]
    ).lower() == "true"

    color = (
        RED if significant and effect < 0
        else GREEN if significant
        else SLATE
    )

    ax.errorbar(
        effect,
        i,
        xerr=errors,
        fmt="o",
        color=color,
        capsize=5,
        markersize=8,
        linewidth=2
    )

ax.set_yticks(range(len(financial)))
ax.set_yticklabels(financial["label"])

ax.axvline(
    0,
    color=NAVY,
    linestyle="--"
)

ax.set_xlabel(
    "Treatment minus control (INR per assigned user)"
)

ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID)

save(fig, "06_financial_confidence_intervals.png")


# -------------------------------------------------
# CHART 7: DEMAND FORECAST
# -------------------------------------------------

history = load("historical_night_demand.csv")
forecast = load("night_demand_forecast.csv")

history["order_date"] = pd.to_datetime(
    history["order_date"]
)

forecast["order_date"] = pd.to_datetime(
    forecast["order_date"]
)

fig, ax = create_chart(
    "Night demand forecast from 22 November 2026",
    "Daily night orders"
)

ax.plot(
    history["order_date"],
    history["orders"],
    color=NAVY,
    linewidth=1.8,
    label="Observed demand"
)

ax.plot(
    forecast["order_date"],
    forecast["forecast_orders"],
    color=INDIGO,
    linewidth=2.2,
    linestyle="--",
    label="Random Forest forecast"
)

ax.fill_between(
    forecast["order_date"],
    forecast["illustrative_lower"],
    forecast["illustrative_upper"],
    color=INDIGO,
    alpha=0.15,
    label="Illustrative error band"
)

ax.axhline(
    forecast["daily_break_even_orders"].iloc[0],
    color=RED,
    linestyle="--",
    linewidth=1.5,
    label="Break-even demand"
)

ax.axvline(
    history["order_date"].max(),
    color=SLATE,
    linestyle=":"
)

ax.xaxis.set_major_formatter(
    mdates.DateFormatter("%d %b")
)

ax.xaxis.set_major_locator(
    mdates.WeekdayLocator(interval=2)
)

ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.15),
    ncol=2,
    frameon=False
)

save(fig, "07_demand_forecast.png")


# -------------------------------------------------
# CHART 8: BREAK-EVEN SENSITIVITY
# -------------------------------------------------

scenarios = load("forecast_financial_scenarios.csv")

scenarios = scenarios.sort_values(
    "demand_change_pct"
)

fig, ax = create_chart(
    "Profitability under alternative demand scenarios",
    "Forecast contribution margin (INR lakh)"
)

margins = (
    scenarios["contribution_margin"] / 100000
)

bars = ax.bar(
    [
        f"{value:+.0f}%"
        for value in scenarios["demand_change_pct"]
    ],
    margins,
    color=[
        GREEN if value >= 0 else RED
        for value in margins
    ],
    width=0.55
)

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=5,
    fontsize=9
)

ax.set_xlabel("Change from baseline forecast demand")
ax.axhline(0, color=NAVY, linewidth=0.8)
ax.margins(y=0.25)

save(fig, "08_break_even_sensitivity.png")


# -------------------------------------------------
# FINAL VALIDATION
# -------------------------------------------------

expected = [
    "01_data_cleaning.png",
    "02_day_night_profitability.png",
    "03_city_profitability.png",
    "04_night_margin_waterfall.png",
    "05_experiment_novelty.png",
    "06_financial_confidence_intervals.png",
    "07_demand_forecast.png",
    "08_break_even_sensitivity.png"
]

for filename in expected:

    path = OUTPUT / filename

    assert path.exists(), f"Missing: {filename}"

    assert path.stat().st_size > 0

print("\n" + "=" * 60)
print("REPORT FIGURE GENERATION COMPLETE")
print(f"Charts generated: {len(expected)}")
print("Resolution: 300 DPI")
print(f"Output: {OUTPUT}")
print("FIGURE VALIDATION: PASS")
print("=" * 60)
