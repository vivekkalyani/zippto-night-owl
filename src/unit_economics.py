
"""
Zippto Night Owl
Unit Economics and Profitability Analysis
Requirement: M2
"""

from pathlib import Path
import duckdb
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

DB = ROOT / "data" / "warehouse" / "zippto.duckdb"
SQL = ROOT / "sql"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)

# 1. Execute city-level SQL analysis

query = (
    SQL / "01_unit_economics.sql"
).read_text()

city_economics = con.execute(query).fetchdf()

city_economics.to_csv(
    REPORTS / "unit_economics_by_city.csv",
    index=False
)

print("\n" + "=" * 70)
print("1. CITY-LEVEL UNIT ECONOMICS")
print("=" * 70)

print(city_economics[[
    "city",
    "hour_band",
    "orders",
    "aov",
    "net_revenue",
    "store_cost",
    "contribution_margin",
    "margin_per_order"
]].to_string(index=False))

# 2. Calculate overall day vs night economics

sum_columns = [
    "orders",
    "gross_gmv",
    "refunds",
    "net_gmv",
    "discounts",
    "delivery_fees",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "store_cost",
    "total_operating_cost",
    "contribution_margin"
]

overall = (
    city_economics
    .groupby("hour_band", as_index=False)[sum_columns]
    .sum()
)

overall["aov"] = (
    overall["gross_gmv"] / overall["orders"]
)

overall["margin_per_order"] = (
    overall["contribution_margin"] / overall["orders"]
)

overall["refund_rate_pct"] = (
    100 * overall["refunds"] / overall["gross_gmv"]
)

overall["margin_pct_of_revenue"] = (
    100 * overall["contribution_margin"]
    / overall["net_revenue"]
)

overall["revenue_per_order"] = (
    overall["net_revenue"] / overall["orders"]
)

overall["cost_per_order"] = (
    overall["total_operating_cost"] / overall["orders"]
)

overall["store_cost_per_order"] = (
    overall["store_cost"] / overall["orders"]
)

overall = overall.round(2)

overall.to_csv(
    REPORTS / "unit_economics_day_vs_night.csv",
    index=False
)

print("\n" + "=" * 70)
print("2. DAY VS NIGHT PROFITABILITY")
print("=" * 70)

print(overall.T.to_string())

# 3. Rank cities by night profitability

night_cities = (
    city_economics[
        city_economics["hour_band"].eq("Night")
    ]
    .sort_values("margin_per_order")
    .reset_index(drop=True)
    .copy()
)

night_cities["profitability_rank_worst_first"] = (
    night_cities.index + 1
)

night_cities.to_csv(
    REPORTS / "night_city_profitability.csv",
    index=False
)

print("\n" + "=" * 70)
print("3. NIGHT PROFITABILITY BY CITY")
print("=" * 70)

print(night_cities[[
    "city",
    "orders",
    "contribution_margin",
    "margin_per_order"
]].to_string(index=False))

# 4. Break-even analysis

night = overall[
    overall["hour_band"].eq("Night")
].iloc[0]

variable_margin = (
    night["net_revenue"]
    - night["rider_cost"]
    - night["packaging_cost"]
)

variable_margin_per_order = (
    variable_margin / night["orders"]
)

print("\n" + "=" * 70)
print("4. NIGHT BREAK-EVEN ANALYSIS")
print("=" * 70)

print(
    "Variable margin per order:",
    round(variable_margin_per_order, 2)
)

print(
    "Fixed cost:",
    round(night["store_cost"], 2)
)

if variable_margin_per_order > 0:

    break_even_orders = int(np.ceil(
        night["store_cost"]
        / variable_margin_per_order
    ))

    required_growth = (
        break_even_orders / night["orders"] - 1
    ) * 100

    print("Actual night orders:", int(night["orders"]))
    print("Break-even night orders:", break_even_orders)
    print(
        "Additional orders required:",
        max(0, break_even_orders - int(night["orders"]))
    )
    print(
        "Required demand growth (%):",
        round(max(0, required_growth), 2)
    )

else:

    print(
        "Break-even is not achievable through "
        "volume growth alone at current unit economics."
    )

# 5. Hourly performance

hourly = con.execute("""
    SELECT
        hour,
        hour_band,
        COUNT(*) AS orders,
        ROUND(AVG(gmv), 2) AS aov,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(rider_cost), 2) AS rider_cost,
        ROUND(SUM(packaging_cost), 2) AS packaging_cost,
        ROUND(SUM(allocated_store_cost), 2)
            AS allocated_store_cost,
        ROUND(SUM(contribution_margin), 2)
            AS contribution_margin,
        ROUND(AVG(contribution_margin), 2)
            AS margin_per_order
    FROM vw_order_profitability
    WHERE since_launch
    GROUP BY hour, hour_band
    ORDER BY hour
""").fetchdf()

hourly.to_csv(
    REPORTS / "hourly_profitability.csv",
    index=False
)

print("\n" + "=" * 70)
print("5. NIGHT HOURLY PERFORMANCE")
print("=" * 70)

print(
    hourly[hourly["hour_band"].eq("Night")]
    .to_string(index=False)
)

# 6. Financial validation

print("\n" + "=" * 70)
print("6. FINANCIAL VALIDATION")
print("=" * 70)

assert overall["orders"].sum() == 173726

assert int(night["orders"]) == 29343

assert np.isclose(
    overall["store_cost"].sum(),
    2060800,
    atol=0.01,
    rtol=0
)

assert np.allclose(
    overall["contribution_margin"],
    overall["net_revenue"]
    - overall["total_operating_cost"],
    atol=0.10,
    rtol=0
)

ledger = con.execute("""
    SELECT
        SUM(fixed_cost) AS fixed_cost,
        SUM(idle_store_cost) AS idle_cost
    FROM fact_store_nights
""").fetchdf()

assert np.isclose(
    overall["store_cost"].sum(),
    ledger["fixed_cost"].iloc[0],
    atol=0.01,
    rtol=0
)

print("Order reconciliation: PASS")
print("Fixed cost reconciliation: PASS")
print("Contribution margin reconciliation: PASS")

print(
    "Idle costs retained in city and overall reports:",
    ledger["idle_cost"].iloc[0]
)

con.close()

print("\nUNIT ECONOMICS ANALYSIS COMPLETED")
