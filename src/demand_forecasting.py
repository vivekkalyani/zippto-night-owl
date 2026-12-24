
"""
Zippto Night Owl
28-Day Night Demand Forecasting

Bonus B2

Models:
1. Seasonal Naive
2. Ridge Regression
3. Random Forest

Validation:
Expanding-window chronological backtesting
"""

from pathlib import Path
import duckdb
import pandas as pd
import numpy as np

from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

ROOT = Path(__file__).resolve().parents[1]

DB = ROOT / "data" / "warehouse" / "zippto.duckdb"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)

# ==================================================
# 1. DAILY NIGHT DEMAND
# ==================================================

daily = con.execute("""
    WITH calendar AS (

        SELECT CAST(day AS DATE) AS order_date

        FROM generate_series(
            DATE '2026-09-28',
            DATE '2026-11-22',
            INTERVAL 1 DAY
        ) AS t(day)

    ),

    demand AS (

        SELECT
            CAST(order_date AS DATE) AS order_date,
            COUNT(*) AS orders

        FROM fact_orders

        WHERE since_launch
          AND hour_band = 'Night'

        GROUP BY 1
    )

    SELECT
        c.order_date,
        COALESCE(d.orders, 0) AS orders

    FROM calendar c

    LEFT JOIN demand d
        ON c.order_date = d.order_date

    ORDER BY c.order_date
""").fetchdf()

daily["order_date"] = pd.to_datetime(
    daily["order_date"]
)

daily["orders"] = daily["orders"].astype(float)

assert len(daily) == 56
assert daily["orders"].sum() == 29343

daily.to_csv(
    REPORTS / "historical_night_demand.csv",
    index=False
)

print("\nHISTORICAL DEMAND VALIDATED")
print("Historical days:", len(daily))
print("Total night orders:", int(daily["orders"].sum()))
print("Average daily orders:", round(daily["orders"].mean(), 2))

# ==================================================
# 2. TIME-SERIES FEATURES
# ==================================================

START_DATE = daily["order_date"].min()

FEATURES = [
    "trend",
    "weekday_sin",
    "weekday_cos",
    "weekend",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_7",
    "rolling_14"
]


def make_features(date, history):

    date = pd.Timestamp(date)

    weekday = date.weekday()

    return {
        "trend": (date - START_DATE).days,

        "weekday_sin":
            np.sin(2 * np.pi * weekday / 7),

        "weekday_cos":
            np.cos(2 * np.pi * weekday / 7),

        "weekend":
            int(weekday >= 5),

        "lag_1": history[-1],
        "lag_7": history[-7],
        "lag_14": history[-14],

        "rolling_7":
            np.mean(history[-7:]),

        "rolling_14":
            np.mean(history[-14:])
    }


def training_data(frame):

    values = frame["orders"].tolist()
    dates = frame["order_date"].tolist()

    rows = []
    targets = []

    for i in range(14, len(frame)):

        rows.append(
            make_features(
                dates[i],
                values[:i]
            )
        )

        targets.append(values[i])

    return (
        pd.DataFrame(rows)[FEATURES],
        np.asarray(targets)
    )


# ==================================================
# 3. MODEL DEFINITIONS
# ==================================================

MODELS = [
    "Seasonal Naive",
    "Ridge Regression",
    "Random Forest"
]


def fit_model(name, frame):

    if name == "Seasonal Naive":
        return None

    X, y = training_data(frame)

    if name == "Ridge Regression":

        model = make_pipeline(
            StandardScaler(),
            Ridge(alpha=10.0)
        )

    elif name == "Random Forest":

        model = RandomForestRegressor(
            n_estimators=300,
            max_depth=4,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        )

    else:
        raise ValueError(name)

    model.fit(X, y)

    return model


# ==================================================
# 4. RECURSIVE FORECAST
# ==================================================

def forecast(name, model, train, horizon):

    history = train["orders"].tolist()

    dates = pd.date_range(
        train["order_date"].max()
        + pd.Timedelta(days=1),
        periods=horizon,
        freq="D"
    )

    predictions = []

    for date in dates:

        if name == "Seasonal Naive":

            prediction = history[-7]

        else:

            X = pd.DataFrame([
                make_features(date, history)
            ])[FEATURES]

            prediction = float(
                model.predict(X)[0]
            )

        prediction = max(0.0, prediction)

        predictions.append(prediction)

        # Only predictions enter future history.
        # No future actual values are used.

        history.append(prediction)

    return pd.DataFrame({
        "order_date": dates,
        "forecast_orders": predictions
    })


# ==================================================
# 5. EXPANDING-WINDOW BACKTESTING
# ==================================================

backtest_rows = []
prediction_rows = []

# Evaluate on three unseen 7-day windows.

for train_end in [35, 42, 49]:

    train = daily.iloc[:train_end].copy()

    test = daily.iloc[
        train_end:train_end + 7
    ].copy()

    for name in MODELS:

        model = fit_model(name, train)

        predicted = forecast(
            name,
            model,
            train,
            len(test)
        )

        actual = test["orders"].to_numpy()

        pred = predicted[
            "forecast_orders"
        ].to_numpy()

        mae = mean_absolute_error(
            actual, pred
        )

        rmse = np.sqrt(
            mean_squared_error(actual, pred)
        )

        wape = (
            100 * np.abs(actual - pred).sum()
            / actual.sum()
        )

        backtest_rows.append({
            "model": name,
            "training_days": train_end,
            "validation_start":
                test["order_date"].min(),

            "validation_end":
                test["order_date"].max(),

            "mae": mae,
            "rmse": rmse,
            "wape_pct": wape
        })

        for date, a, p in zip(
            test["order_date"],
            actual,
            pred
        ):

            prediction_rows.append({
                "model": name,
                "training_days": train_end,
                "order_date": date,
                "actual_orders": a,
                "forecast_orders": p,
                "residual": a - p
            })


backtests = pd.DataFrame(backtest_rows)

backtests.to_csv(
    REPORTS / "forecast_backtests.csv",
    index=False
)

backtest_predictions = pd.DataFrame(
    prediction_rows
)

backtest_predictions.to_csv(
    REPORTS / "forecast_backtest_predictions.csv",
    index=False
)

comparison = (
    backtests.groupby("model", as_index=False)
    .agg(
        mean_mae=("mae", "mean"),
        mean_rmse=("rmse", "mean"),
        mean_wape_pct=("wape_pct", "mean")
    )
    .sort_values("mean_mae")
    .reset_index(drop=True)
)

comparison["rank"] = comparison.index + 1

comparison.to_csv(
    REPORTS / "forecast_model_comparison.csv",
    index=False
)

best_model = comparison.iloc[0]["model"]

print("\n" + "=" * 70)
print("1. MODEL COMPARISON")
print("=" * 70)

print(comparison.round(3).to_string(index=False))

print("\nSelected model:", best_model)

# ==================================================
# 6. FINAL 28-DAY FORECAST
# ==================================================

final_model = fit_model(
    best_model,
    daily
)

future = forecast(
    best_model,
    final_model,
    daily,
    horizon=28
)

future["model"] = best_model

future["forecast_week"] = (
    np.arange(len(future)) // 7 + 1
)

# Empirical error bands from backtesting.
# These are illustrative, not calibrated
# 95% prediction intervals.

residuals = backtest_predictions.loc[
    backtest_predictions["model"].eq(best_model),
    "residual"
].to_numpy()

lower_error, upper_error = np.quantile(
    residuals,
    [0.025, 0.975]
)

future["illustrative_lower"] = np.maximum(
    0,
    future["forecast_orders"] + lower_error
)

future["illustrative_upper"] = np.maximum(
    0,
    future["forecast_orders"] + upper_error
)

# ==================================================
# 7. FINANCIAL FORECAST
# ==================================================

economics = con.execute("""
    SELECT
        COUNT(*) AS orders,

        SUM(variable_contribution_margin)
            AS variable_margin

    FROM vw_order_economics

    WHERE since_launch
      AND hour_band = 'Night'
""").fetchdf()

ledger = con.execute("""
    SELECT
        SUM(fixed_cost) AS fixed_cost,
        COUNT(DISTINCT night_date) AS nights
    FROM fact_store_nights
""").fetchdf()

variable_margin_per_order = (
    economics["variable_margin"].iloc[0]
    / economics["orders"].iloc[0]
)

daily_fixed_cost = (
    ledger["fixed_cost"].iloc[0]
    / ledger["nights"].iloc[0]
)

future["variable_margin_per_order"] = (
    variable_margin_per_order
)

future["daily_fixed_cost"] = daily_fixed_cost

future["forecast_contribution_margin"] = (
    future["forecast_orders"]
    * variable_margin_per_order
    - daily_fixed_cost
)

if variable_margin_per_order > 0:

    daily_break_even = int(np.ceil(
        daily_fixed_cost
        / variable_margin_per_order
    ))

else:

    daily_break_even = np.nan

future["daily_break_even_orders"] = (
    daily_break_even
)

future.to_csv(
    REPORTS / "night_demand_forecast.csv",
    index=False
)

# ==================================================
# 8. WEEKLY FORECAST
# ==================================================

weekly = (
    future.groupby("forecast_week", as_index=False)
    .agg(
        week_start=("order_date", "min"),
        week_end=("order_date", "max"),
        forecast_orders=("forecast_orders", "sum"),
        fixed_cost=("daily_fixed_cost", "sum"),

        forecast_contribution_margin=(
            "forecast_contribution_margin",
            "sum"
        )
    )
)

weekly["break_even_orders"] = np.ceil(
    weekly["fixed_cost"]
    / variable_margin_per_order
) if variable_margin_per_order > 0 else np.nan

weekly["order_gap_to_break_even"] = (
    weekly["break_even_orders"]
    - weekly["forecast_orders"]
).clip(lower=0)

weekly.to_csv(
    REPORTS / "weekly_demand_forecast.csv",
    index=False
)

print("\n" + "=" * 70)
print("2. FOUR-WEEK NIGHT DEMAND FORECAST")
print("=" * 70)

print(
    weekly.round({
        col: 2
        for col in weekly.select_dtypes(
            include="number"
        ).columns
    }).to_string(index=False)
)

# ==================================================
# 9. SCENARIO ANALYSIS
# ==================================================

forecast_orders = future["forecast_orders"].sum()

fixed_cost = future["daily_fixed_cost"].sum()

scenarios = []

for change in [-0.20, -0.10, 0, 0.10, 0.20, 0.40]:

    orders = forecast_orders * (1 + change)

    margin = (
        orders * variable_margin_per_order
        - fixed_cost
    )

    scenarios.append({
        "demand_change_pct": change * 100,
        "forecast_orders": orders,
        "variable_margin_per_order":
            variable_margin_per_order,

        "fixed_cost": fixed_cost,
        "contribution_margin": margin,
        "profitable": margin >= 0
    })

scenario_df = pd.DataFrame(scenarios)

scenario_df.to_csv(
    REPORTS / "forecast_financial_scenarios.csv",
    index=False
)

print("\n" + "=" * 70)
print("3. FINANCIAL SCENARIOS")
print("=" * 70)

print(scenario_df.round(2).to_string(index=False))

print("\n" + "=" * 70)
print("4. FORECAST EXECUTIVE SUMMARY")
print("=" * 70)

print("Selected model:", best_model)

print(
    "Forecasted 28-day orders:",
    round(forecast_orders)
)

print(
    "Average forecasted daily orders:",
    round(forecast_orders / 28, 2)
)

print(
    "Daily break-even orders:",
    daily_break_even
)

print(
    "Forecasted contribution margin:",
    round(
        future["forecast_contribution_margin"].sum(),
        2
    )
)

print(
    "28-day fixed operating cost:",
    round(fixed_cost, 2)
)

# ==================================================
# 10. FINAL VALIDATION
# ==================================================

assert len(future) == 28

assert future["forecast_orders"].ge(0).all()

assert future["order_date"].min() == (
    daily["order_date"].max()
    + pd.Timedelta(days=1)
)

assert future["order_date"].is_unique

assert len(weekly) == 4

assert len(backtests) == 9

assert np.isclose(
    fixed_cost,
    1030400,
    atol=0.01,
    rtol=0
)

print("\nFORECAST VALIDATION: PASS")

con.close()

print("\nDEMAND FORECASTING COMPLETED")
