
"""
ZIPPTO | NIGHT OWL
Executive Decision Intelligence Platform
India AI Open 2026
"""

from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from src.analytics_assistant import ask_zippto
from src.bootstrap import initialize_data

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "dashboard" / "data"
REPORTS = ROOT / "reports"

st.set_page_config(
    page_title="Zippto | Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 1. DESIGN SYSTEM
# ==================================================

PRIMARY = "#818CF8"
GREEN = "#10B981"
RED = "#F87171"
BLUE = "#38BDF8"
GOLD = "#FBBF24"
BG = "#0B1220"
SURFACE = "#162236"

COLORS = {
    "Day": BLUE,
    "Night": PRIMARY,
    "control": BLUE,
    "free_delivery": PRIMARY
}

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

[data-testid="stMetric"] {
    background-color: #162236;
    border: 1px solid #263449;
    padding: 18px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    font-size: 28px;
    font-weight: 700;
}

[data-testid="stSidebar"] {
    background-color: #111827;
}

h1, h2, h3 {
    letter-spacing: -0.5px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 2. DATA LOADING
# ==================================================

@st.cache_data
def load_data():
    initialize_data()

    cube = pd.read_parquet(
        DATA / "analytics_cube.parquet"
    )

    customers = pd.read_parquet(
        DATA / "customer_frequency.parquet"
    )

    ledger = pd.read_parquet(
        DATA / "store_night_ledger.parquet"
    )

    cube["order_date"] = pd.to_datetime(
        cube["order_date"]
    )

    ledger["night_date"] = pd.to_datetime(
        ledger["night_date"]
    )

    return cube, customers, ledger


@st.cache_data
def report(name):

    return pd.read_csv(REPORTS / name)


try:

    cube, customers, ledger = load_data()

except FileNotFoundError:

    st.error(
        "Dashboard data is missing. "
        "Run python src/prepare_dashboard_data.py"
    )

    st.stop()


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

def divide(a, b):

    return a / b if b else np.nan


def money(value):

    if pd.isna(value):
        return "N/A"

    sign = "-" if value < 0 else ""
    value = abs(value)

    if value >= 10000000:
        return f"{sign}₹{value / 10000000:.2f} Cr"

    if value >= 100000:
        return f"{sign}₹{value / 100000:.2f} L"

    return f"{sign}₹{value:,.2f}"


def percent(value):

    return (
        f"{value:.2f}%"
        if pd.notna(value)
        else "N/A"
    )


def chart(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(
            family="Arial",
            color="#F8FAFC",
            size=12
        ),
        margin=dict(
            l=20, r=20, t=55, b=20
        ),
        legend_title_text="",
        hovermode="closest"
    )

    fig.update_xaxes(
        gridcolor="#263449"
    )

    fig.update_yaxes(
        gridcolor="#263449"
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={
            "displaylogo": False,
            "scrollZoom": False
        }
    )


def aggregate(frame, dimensions):

    metrics = [
        "orders",
        "gross_gmv",
        "net_gmv",
        "refunds",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "store_cost",
        "contribution_margin",
        "variable_margin",
        "on_time_orders"
    ]

    result = (
        frame.groupby(
            dimensions,
            as_index=False,
            observed=True
        )[metrics].sum()
    )

    result["aov"] = (
        result["gross_gmv"]
        / result["orders"]
    )

    result["margin_per_order"] = (
        result["contribution_margin"]
        / result["orders"]
    )

    result["on_time_pct"] = (
        100 * result["on_time_orders"]
        / result["orders"]
    )

    result["refund_rate_pct"] = (
        100 * result["refunds"]
        / result["gross_gmv"]
    )

    return result


# ==================================================
# 4. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("🌙 ZIPPTO")
st.sidebar.caption(
    "NIGHT OWL | INTELLIGENCE PLATFORM"
)

page = st.sidebar.radio(
    "WORKSPACE",
 [
    "Executive Overview",
    "Profitability Intelligence",
    "Experiment Lab",
    "Customer Insights",
    "Demand Forecast",
    "Ask Zippto"
 ]
)

st.sidebar.divider()

st.sidebar.subheader("Global filters")

cities = st.sidebar.multiselect(
    "City",
    sorted(cube["city"].unique()),
    default=sorted(cube["city"].unique())
)

weeks = st.sidebar.multiselect(
    "Launch week",
    sorted(cube["launch_week"].unique()),
    default=sorted(cube["launch_week"].unique())
)

bands = st.sidebar.multiselect(
    "Hour band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

groups = st.sidebar.multiselect(
    "Experiment group",
    ["control", "free_delivery"],
    default=["control", "free_delivery"]
)

st.sidebar.divider()

st.sidebar.caption(
    "Analysis period: "
    "28 Sep – 22 Nov 2026"
)

st.sidebar.caption(
    "Built by Vivek Kalyani | India AI Open"
)


# ==================================================
# 5. FILTER DATA
# ==================================================

def apply_filters(frame):

    return frame.loc[
        frame["city"].isin(cities)
        & frame["launch_week"].isin(weeks)
        & frame["hour_band"].isin(bands)
        & frame["experiment_group"].isin(groups)
    ].copy()


filtered = apply_filters(cube)
filtered_customers = apply_filters(customers)

if filtered.empty and page in [
    "Executive Overview",
    "Profitability Intelligence",
    "Customer Insights"
]:

    st.warning(
        "No records match your filters. "
        "Select additional filter values."
    )

    st.stop()


# Actual dataset has no idle store nights.
# Stop if this assumption changes.

if ledger["idle_store_cost"].sum() > 0:

    st.error(
        "Idle store costs require separate "
        "aggregation before dashboard reporting."
    )

    st.stop()


# ==================================================
# 6. KPI CALCULATIONS
# ==================================================

orders = filtered["orders"].sum()

gross_gmv = filtered["gross_gmv"].sum()

net_gmv = filtered["net_gmv"].sum()

margin = filtered["contribution_margin"].sum()

aov = divide(gross_gmv, orders)

margin_per_order = divide(margin, orders)

on_time = 100 * divide(
    filtered["on_time_orders"].sum(),
    orders
)

refund_rate = 100 * divide(
    filtered["refunds"].sum(),
    gross_gmv
)

night_customers = (
    filtered_customers.loc[
        filtered_customers["hour_band"].eq("Night")
    ]
    .groupby("anonymous_id")["orders"]
    .sum()
)

repeat_rate = 100 * divide(
    night_customers.ge(2).sum(),
    len(night_customers)
)


# ==================================================
# PAGE 1 — EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.title("Executive Overview")

    st.caption(
        "Performance monitoring and "
        "strategic decision intelligence"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Delivered orders", f"{orders:,}")
    c2.metric("Gross GMV", money(gross_gmv))
    c2.caption(f"Net GMV: {money(net_gmv)}")
    c3.metric("Average order value", money(aov))

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Contribution margin / order",
        money(margin_per_order)
    )

    c5.metric(
        "Night repeat rate",
        percent(repeat_rate)
    )

    c6.metric(
        "On-time delivery",
        percent(on_time)
    )

    st.divider()

    daily = aggregate(
        filtered,
        ["order_date", "hour_band"]
    )

    left, right = st.columns(2)

    with left:

        fig = px.line(
            daily,
            x="order_date",
            y="orders",
            color="hour_band",
            color_discrete_map=COLORS,
            title="Daily order demand"
        )

        chart(fig)

    with right:

        fig = px.line(
            daily,
            x="order_date",
            y="contribution_margin",
            color="hour_band",
            color_discrete_map=COLORS,
            title="Daily contribution margin"
        )

        chart(fig)

    city = aggregate(
        filtered,
        ["city", "hour_band"]
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            city,
            x="city",
            y="net_gmv",
            color="hour_band",
            barmode="group",
            color_discrete_map=COLORS,
            title="Net GMV by city"
        )

        chart(fig)

    with right:

        fig = px.bar(
            city,
            x="city",
            y="margin_per_order",
            color="hour_band",
            barmode="group",
            color_discrete_map=COLORS,
            title="Contribution margin per order"
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        chart(fig)

    st.subheader("Management performance table")

    st.dataframe(
        city.round(2),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download filtered performance data",
        city.to_csv(index=False),
        file_name="zippto_performance.csv",
        mime="text/csv"
    )

    st.caption(
        "Repeat rate is calculated among customers "
        "with at least one night order in the "
        "selected period and filters."
    )


# ==================================================
# PAGE 2 — PROFITABILITY INTELLIGENCE
# ==================================================

elif page == "Profitability Intelligence":

    st.title("Profitability Intelligence")

    st.caption(
        "Revenue, cost structure and "
        "operating profitability"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Net revenue",
        money(filtered["net_revenue"].sum())
    )

    c2.metric(
        "Variable contribution",
        money(filtered["variable_margin"].sum())
    )

    c3.metric(
        "Allocated store costs",
        money(filtered["store_cost"].sum())
    )

    c4.metric(
        "Contribution margin",
        money(margin)
    )

    st.subheader("Revenue-to-margin bridge")

    revenue = filtered["net_revenue"].sum()

    fig = go.Figure(
        go.Waterfall(
            measure=[
                "absolute",
                "relative",
                "relative",
                "relative",
                "total"
            ],
            x=[
                "Net revenue",
                "Rider costs",
                "Packaging",
                "Store costs",
                "Contribution"
            ],
            y=[
                revenue,
                -filtered["rider_cost"].sum(),
                -filtered["packaging_cost"].sum(),
                -filtered["store_cost"].sum(),
                0
            ],
            increasing={
                "marker": {"color": GREEN}
            },
            decreasing={
                "marker": {"color": RED}
            },
            totals={
                "marker": {"color": PRIMARY}
            }
        )
    )

    chart(fig)

    city = aggregate(
        filtered,
        ["city", "hour_band"]
    )

    hourly = aggregate(
        filtered,
        ["hour"]
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            city,
            x="city",
            y="contribution_margin",
            color="hour_band",
            barmode="group",
            color_discrete_map=COLORS,
            title="City contribution margin"
        )

        chart(fig)

    with right:

        fig = px.bar(
            hourly,
            x="hour",
            y="margin_per_order",
            title="Hourly profitability",
            color="margin_per_order",
            color_continuous_scale=[
                RED, "#64748B", GREEN
            ],
            color_continuous_midpoint=0
        )

        fig.add_hline(y=0)

        chart(fig)

    st.subheader("City profitability heatmap")

    heatmap = city.pivot(
        index="city",
        columns="hour_band",
        values="margin_per_order"
    )

    fig = px.imshow(
        heatmap,
        text_auto=".2f",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        labels={
            "color": "Margin / order"
        }
    )

    chart(fig)

    st.subheader("Store-level drill-down")

    selected_city = st.selectbox(
        "Drill into city",
        sorted(filtered["city"].unique())
    )

    stores = aggregate(
        filtered.loc[
            filtered["city"].eq(selected_city)
        ],
        ["store_id", "hour_band"]
    )

    fig = px.bar(
        stores,
        x="store_id",
        y="margin_per_order",
        color="hour_band",
        barmode="group",
        color_discrete_map=COLORS,
        title=f"Store performance — {selected_city}"
    )

    chart(fig)

    st.dataframe(
        stores.round(2),
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Fixed night-store costs are allocated "
        "across actual store-night orders. "
        "Filtered experiment-group margins include "
        "their allocated share of shared costs."
    )


# ==================================================
# PAGE 3 — EXPERIMENT LAB
# ==================================================

elif page == "Experiment Lab":

    st.title("Experiment Lab")

    st.info(
        "This page uses the complete randomised "
        "experiment population of 42,000 assigned "
        "users. Sidebar filters do not apply."
    )

    summary = report(
        "experiment_group_summary.csv"
    )

    tests = report(
        "experiment_statistical_tests.csv"
    )

    weekly = report(
        "experiment_weekly_effect.csv"
    )

    balance = report(
        "experiment_balance.csv"
    )

    bootstrap = report(
        "experiment_ratio_bootstrap.csv"
    )

    control = summary.loc[
        summary["experiment_group"].eq("control")
    ].iloc[0]

    treatment = summary.loc[
        summary["experiment_group"].eq("free_delivery")
    ].iloc[0]

    lift = 100 * (
        treatment["night_orders_per_user"]
        / control["night_orders_per_user"] - 1
    )

    variable_effect = tests.loc[
        tests["metric"].eq("night_variable_margin"),
        "absolute_effect"
    ].iloc[0]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Assigned customers",
        f"{summary['assigned_users'].sum():,}"
    )

    c2.metric(
        "Night order frequency lift",
        percent(lift)
    )

    c3.metric(
        "Variable margin impact / user",
        money(variable_effect)
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            summary,
            x="experiment_group",
            y="night_orders_per_user",
            color="experiment_group",
            color_discrete_map=COLORS,
            title="Night orders per assigned user"
        )

        chart(fig)

    with right:

        fig = px.bar(
            summary,
            x="experiment_group",
            y="night_variable_margin_per_order",
            color="experiment_group",
            color_discrete_map=COLORS,
            title="Variable margin per night order"
        )

        chart(fig)

    st.subheader("Promotional novelty effect")

    fig = px.line(
        weekly,
        x="launch_week",
        y="relative_lift_pct",
        markers=True,
        title="Weekly treatment lift (%)"
    )

    fig.update_traces(
        line_color=PRIMARY,
        line_width=3
    )

    fig.add_hline(
        y=0,
        line_dash="dash"
    )

    chart(fig)

    st.subheader("Financial treatment effects")

    financial = tests.loc[
        tests["metric"].isin([
            "night_variable_margin",
            "night_margin",
            "day_margin",
            "total_margin"
        ])
    ].copy()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=financial["absolute_effect"],
            y=financial["metric"],
            mode="markers",
            marker=dict(
                color=PRIMARY,
                size=11
            ),
            error_x=dict(
                type="data",
                symmetric=False,
                array=(
                    financial["ci_upper"]
                    - financial["absolute_effect"]
                ),
                arrayminus=(
                    financial["absolute_effect"]
                    - financial["ci_lower"]
                )
            )
        )
    )

    fig.add_vline(
        x=0,
        line_dash="dash"
    )

    fig.update_layout(
        title="Treatment effects with 95% CIs",
        xaxis_title="INR per assigned user"
    )

    chart(fig)

    with st.expander("Randomisation diagnostics"):

        st.write(
            "Sample ratio mismatch p-value: 0.338879"
        )

        st.write(
            "City assignment balance p-value: 0.492489"
        )

        st.dataframe(
            balance,
            width="stretch",
            hide_index=True
        )

    with st.expander("Complete experiment results"):

        st.dataframe(
            summary,
            width="stretch",
            hide_index=True
        )

    with st.expander("Statistical significance"):

        st.dataframe(
            tests,
            width="stretch",
            hide_index=True,
            column_config={
                "p_value":
                    st.column_config.NumberColumn(
                        format="%.3e"
                    ),
                "holm_adjusted_p":
                    st.column_config.NumberColumn(
                        format="%.3e"
                    )
            }
        )

    with st.expander("Customer-level bootstrap results"):

        st.dataframe(
            bootstrap,
            width="stretch",
            hide_index=True
        )

    st.subheader("Daytime spillover")

    st.dataframe(
        report("daytime_spillover.csv"),
        width="stretch",
        hide_index=True
    )

    st.warning(
        "Free delivery increases night order frequency "
        "but reduces variable contribution per user. "
        "The promotional lift declines over time. "
        "No statistically significant daytime "
        "spillover was detected."
    )


# ==================================================
# PAGE 4 — CUSTOMER INSIGHTS
# ==================================================

elif page == "Customer Insights":

    st.title("Customer Insights")

    st.caption(
        "Customer behaviour and operational quality"
    )

    active = filtered_customers[
        "anonymous_id"
    ].nunique()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Active customers",
        f"{active:,}"
    )

    c2.metric(
        "Night repeat rate",
        percent(repeat_rate)
    )

    c3.metric(
        "Refund rate",
        percent(refund_rate)
    )

    c4.metric(
        "On-time delivery",
        percent(on_time)
    )

    frequency = (
        night_customers
        .clip(upper=10)
        .value_counts()
        .sort_index()
        .rename_axis("frequency")
        .reset_index(name="customers")
    )

    frequency["frequency"] = (
        frequency["frequency"].astype(str)
        .replace({"10": "10+"})
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            frequency,
            x="frequency",
            y="customers",
            title="Night purchase frequency",
            color_discrete_sequence=[PRIMARY]
        )

        chart(fig)

    with right:

        night_count = len(night_customers)

        if night_count:

            fig = go.Figure(
                go.Pie(
                    labels=[
                        "One-time buyer",
                        "Repeat buyer"
                    ],
                    values=[
                        night_customers.eq(1).sum(),
                        night_customers.ge(2).sum()
                    ],
                    hole=0.65,
                    marker=dict(
                        colors=[BLUE, GREEN]
                    )
                )
            )

            fig.update_layout(
                title="Night customer retention proxy"
            )

            chart(fig)

        else:

            st.info(
                "Select Night to view repeat behaviour."
            )

    operations = aggregate(
        filtered,
        ["city", "hour_band"]
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            operations,
            x="city",
            y="on_time_pct",
            color="hour_band",
            barmode="group",
            color_discrete_map=COLORS,
            title="On-time delivery by city"
        )

        chart(fig)

    with right:

        fig = px.bar(
            operations,
            x="city",
            y="refund_rate_pct",
            color="hour_band",
            barmode="group",
            color_discrete_map=COLORS,
            title="Refund rate by city"
        )

        chart(fig)

    st.subheader("Weekly customer engagement")

    weekly_customers = (
        filtered_customers.groupby(
            ["launch_week", "hour_band"],
            as_index=False
        )
        .agg(
            active_customers=(
                "anonymous_id", "nunique"
            ),
            orders=("orders", "sum")
        )
    )

    fig = px.line(
        weekly_customers,
        x="launch_week",
        y="active_customers",
        color="hour_band",
        color_discrete_map=COLORS,
        markers=True,
        title="Weekly active customers"
    )

    chart(fig)

    st.caption(
        "Repeat purchasing is a descriptive "
        "engagement metric, not proof of "
        "long-term customer habit."
    )


# ==================================================
# PAGE 5 — DEMAND FORECAST
# ==================================================

elif page == "Demand Forecast":

    st.title("Demand Forecast")

    st.caption(
        "Forecast period: 23 November - 20 December 2026 | "
        "Historical cutoff: 22 November 2026"
    )

    st.info(
        "This is a four-week forecast generated from the "
        "competition dataset cutoff, not a live forecast "
        "from today's date."
    )

    st.info(
        "Portfolio-level forecast for all four cities. "
        "Sidebar filters do not apply."
    )

    historical = report(
        "historical_night_demand.csv"
    )

    future = report(
        "night_demand_forecast.csv"
    )

    weekly = report(
        "weekly_demand_forecast.csv"
    )

    comparison = report(
        "forecast_model_comparison.csv"
    )

    best = comparison.sort_values(
        "rank"
    ).iloc[0]

    forecast_orders = future[
        "forecast_orders"
    ].sum()

    fixed_cost = future[
        "daily_fixed_cost"
    ].sum()

    variable_margin = future[
        "variable_margin_per_order"
    ].iloc[0]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Selected model",
        best["model"]
    )

    c2.metric(
        "Validation WAPE",
        percent(best["mean_wape_pct"])
    )

    c3.metric(
        "28-day forecast",
        f"{forecast_orders:,.0f}"
    )

    c4.metric(
        "Projected contribution",
        money(
            forecast_orders
            * variable_margin
            - fixed_cost
        )
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=historical["order_date"],
            y=historical["orders"],
            name="Historical demand",
            line=dict(color=BLUE)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=future["order_date"],
            y=future["illustrative_upper"],
            mode="lines",
            line=dict(width=0),
            showlegend=False
        )
    )

    fig.add_trace(
        go.Scatter(
            x=future["order_date"],
            y=future["illustrative_lower"],
            mode="lines",
            fill="tonexty",
            fillcolor="rgba(129,140,248,0.18)",
            line=dict(width=0),
            name="Illustrative error band"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=future["order_date"],
            y=future["forecast_orders"],
            name="Forecast demand",
            line=dict(
                color=PRIMARY,
                dash="dash",
                width=3
            )
        )
    )

    fig.add_hline(
        y=future[
            "daily_break_even_orders"
        ].iloc[0],
        line_color=RED,
        line_dash="dot",
        annotation_text="Daily break-even"
    )

    fig.update_layout(
        title="Historical and forecast night demand"
    )

    chart(fig)

    st.caption(
        "Forecast origin: 22 November 2026. "
        "Forecast period: 23 November – 20 December. "
        "Error bands are illustrative, not calibrated "
        "prediction intervals."
    )

    st.subheader("Model leaderboard")

    st.dataframe(
        comparison.round(3),
        width="stretch",
        hide_index=True
    )

    st.subheader("Weekly demand vs break-even")

    fig = go.Figure()

    fig.add_bar(
        x=weekly["forecast_week"],
        y=weekly["forecast_orders"],
        name="Forecast orders",
        marker_color=PRIMARY
    )

    fig.add_bar(
        x=weekly["forecast_week"],
        y=weekly["break_even_orders"],
        name="Break-even orders",
        marker_color=RED
    )

    fig.update_layout(
        barmode="group",
        xaxis_title="Forecast week"
    )

    chart(fig)

    st.divider()

    st.subheader("What-if profitability simulator")

    left, right = st.columns(2)

    with left:

        growth = st.slider(
            "Demand growth (%)",
            -20, 100, 0, 5
        )

        cost_reduction = st.slider(
            "Fixed cost reduction (%)",
            0, 60, 0, 5
        )

    with right:

        margin_change = st.slider(
            "Variable margin change per order (₹)",
            -20, 40, 0, 1
        )

    projected_orders = (
        forecast_orders * (1 + growth / 100)
    )

    projected_fixed = (
        fixed_cost * (1 - cost_reduction / 100)
    )

    projected_variable = (
        variable_margin + margin_change
    )

    projected_margin = (
        projected_orders * projected_variable
        - projected_fixed
    )

    break_even = (
        np.ceil(
            projected_fixed / projected_variable
        )
        if projected_variable > 0
        else np.nan
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Projected orders",
        f"{projected_orders:,.0f}"
    )

    c2.metric(
        "Break-even orders",
        f"{break_even:,.0f}"
    )

    c3.metric(
        "Projected contribution",
        money(projected_margin)
    )

    if projected_margin >= 0:

        st.success(
            "This scenario reaches profitability."
        )

    else:

        st.error(
            "This scenario remains loss-making."
        )

    st.caption(
        "Scenario assumptions are independently "
        "adjustable. This is a financial sensitivity "
        "model, not a causal prediction of operational "
        "changes."
    )


# ==================================================
# PAGE 6 — ASK ZIPPTO
# ==================================================

elif page == "Ask Zippto":

    st.title("Ask Zippto")

    st.caption(
        "Natural-language business intelligence copilot"
    )

    st.info(
        "Answers are retrieved from validated "
        "analytical reports using NLP question "
        "matching. This is not a generative LLM. "
        "Answers use the complete analytical period; "
        "sidebar filters do not apply."
    )

    if "zippto_messages" not in st.session_state:

        st.session_state.zippto_messages = []

    left, right = st.columns([4, 1])

    with right:

        if st.button("Clear chat"):

            st.session_state.zippto_messages = []
            st.rerun()

    st.subheader("Suggested questions")

    suggestions = [
        "Is night delivery profitable?",
        "Which city has worst night profitability?",
        "Does free delivery work?",
        "How many orders to break even?",
        "Forecast night demand",
        "Should Zippto expand night delivery?"
    ]

    selected_question = None

    columns = st.columns(2)

    for i, suggestion in enumerate(suggestions):

        with columns[i % 2]:

            if st.button(
                suggestion,
                key=f"suggestion_{i}",
                width="stretch"
            ):

                selected_question = suggestion

    st.divider()

    for message in st.session_state.zippto_messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("source"):

                st.caption(
                    "Source: " + message["source"]
                )

            if message.get("table") is not None:

                st.dataframe(
                    message["table"],
                    hide_index=True,
                    width="stretch"
                )

    prompt = st.chat_input(
        "Ask about Zippto's business performance..."
    )

    question = selected_question or prompt

    if question:

        st.session_state.zippto_messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Retrieving validated insights..."
            ):

                result = ask_zippto(question)

            st.markdown(result["answer"])

            if result.get("source"):

                st.caption(
                    "Source: " + result["source"]
                )

            if result.get("table") is not None:

                st.dataframe(
                    result["table"],
                    hide_index=True,
                    width="stretch"
                )

            if result.get("intent") != "unknown":

                with st.expander("Retrieval details"):

                    st.write(
                        "Matched topic:",
                        result.get("intent")
                    )

                    st.write(
                        "Text similarity:",
                        round(
                            result.get("similarity", 0),
                            3
                        )
                    )

                    st.caption(
                        "Similarity measures question "
                        "matching, not the probability "
                        "that an answer is correct."
                    )

        st.session_state.zippto_messages.append({
            "role": "assistant",
            "content": result["answer"],
            "source": result.get("source"),
            "table": result.get("table")
        })

# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "ZIPPTO NIGHT OWL | India AI Open 2026 | "
    "Developed by Vivek Kalyani | "
    "Python · DuckDB · SQL · Streamlit · ML"
)
