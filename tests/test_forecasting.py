
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


@pytest.fixture(scope="module")
def history():

    return pd.read_csv(
        REPORTS / "historical_night_demand.csv",
        parse_dates=["order_date"]
    )


@pytest.fixture(scope="module")
def forecast():

    return pd.read_csv(
        REPORTS / "night_demand_forecast.csv",
        parse_dates=["order_date"]
    )


@pytest.fixture(scope="module")
def models():

    return pd.read_csv(
        REPORTS / "forecast_model_comparison.csv"
    )


# 1. Historical coverage

def test_historical_coverage(history):

    assert len(history) == 56

    assert history["order_date"].is_unique

    assert history["orders"].sum() == 29343


# 2. Historical date continuity

def test_historical_continuity(history):

    dates = history["order_date"].sort_values()

    assert dates.diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all()


# 3. Forecast horizon

def test_forecast_horizon(forecast):

    assert len(forecast) == 28

    assert forecast["order_date"].is_unique


# 4. Forecast starts after historical cutoff

def test_forecast_start(history, forecast):

    assert forecast["order_date"].min() == (
        history["order_date"].max()
        + pd.Timedelta(days=1)
    )


# 5. Forecast date continuity

def test_forecast_continuity(forecast):

    dates = forecast["order_date"].sort_values()

    assert dates.diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all()


# 6. Valid forecast values

def test_forecast_values(forecast):

    assert np.isfinite(
        forecast["forecast_orders"]
    ).all()

    assert forecast["forecast_orders"].ge(0).all()


# 7. Forecast error bands

def test_forecast_error_bands(forecast):

    assert (
        forecast["illustrative_lower"]
        <= forecast["forecast_orders"]
    ).all()

    assert (
        forecast["illustrative_upper"]
        >= forecast["forecast_orders"]
    ).all()


# 8. Candidate models

def test_candidate_models(models):

    assert len(models) == 3

    assert models["model"].is_unique

    assert "Random Forest" in set(models["model"])


# 9. Model selection

def test_best_model_selection(models, forecast):

    best = models.loc[
        models["mean_mae"].idxmin(),
        "model"
    ]

    assert forecast["model"].eq(best).all()

    assert best == "Random Forest"


# 10. Backtest coverage

def test_backtest_coverage():

    backtests = pd.read_csv(
        REPORTS / "forecast_backtests.csv"
    )

    assert len(backtests) == 9

    assert backtests.groupby(
        "model"
    ).size().eq(3).all()

    assert set(backtests["training_days"]) == {
        35, 42, 49
    }


# 11. Backtest metric calculations

def test_backtest_metrics():

    predictions = pd.read_csv(
        REPORTS / "forecast_backtest_predictions.csv"
    )

    metrics = pd.read_csv(
        REPORTS / "forecast_backtests.csv"
    )

    for _, row in metrics.iterrows():

        sample = predictions[
            predictions["model"].eq(row["model"])
            & predictions["training_days"].eq(
                row["training_days"]
            )
        ]

        assert len(sample) == 7

        errors = (
            sample["actual_orders"]
            - sample["forecast_orders"]
        )

        mae = errors.abs().mean()

        rmse = np.sqrt(
            (errors ** 2).mean()
        )

        wape = (
            errors.abs().sum()
            / sample["actual_orders"].sum()
            * 100
        )

        assert mae == pytest.approx(
            row["mae"], abs=0.0001
        )

        assert rmse == pytest.approx(
            row["rmse"], abs=0.0001
        )

        assert wape == pytest.approx(
            row["wape_pct"], abs=0.0001
        )


# 12. Model comparison consistency

def test_model_comparison(models):

    backtests = pd.read_csv(
        REPORTS / "forecast_backtests.csv"
    )

    means = backtests.groupby("model")[
        ["mae", "rmse", "wape_pct"]
    ].mean()

    for _, row in models.iterrows():

        actual = means.loc[row["model"]]

        assert actual["mae"] == pytest.approx(
            row["mean_mae"], abs=0.0001
        )

        assert actual["rmse"] == pytest.approx(
            row["mean_rmse"], abs=0.0001
        )

        assert actual["wape_pct"] == pytest.approx(
            row["mean_wape_pct"], abs=0.0001
        )


# 13. Forecast financial calculation

def test_forecast_margin_formula(forecast):

    expected = (
        forecast["forecast_orders"]
        * forecast["variable_margin_per_order"]
        - forecast["daily_fixed_cost"]
    )

    np.testing.assert_allclose(
        expected,
        forecast["forecast_contribution_margin"],
        atol=0.01,
        rtol=0
    )


# 14. Break-even calculation

def test_daily_break_even(forecast):

    expected = np.ceil(
        forecast["daily_fixed_cost"]
        / forecast["variable_margin_per_order"]
    )

    np.testing.assert_array_equal(
        expected,
        forecast["daily_break_even_orders"]
    )


# 15. Weekly forecast reconciliation

def test_weekly_forecast_reconciliation(forecast):

    weekly = pd.read_csv(
        REPORTS / "weekly_demand_forecast.csv"
    )

    assert len(weekly) == 4

    assert weekly["forecast_orders"].sum() == (
        pytest.approx(
            forecast["forecast_orders"].sum(),
            abs=0.01
        )
    )

    assert weekly[
        "forecast_contribution_margin"
    ].sum() == pytest.approx(
        forecast[
            "forecast_contribution_margin"
        ].sum(),
        abs=0.05
    )


# 16. Financial scenario consistency

def test_financial_scenarios():

    scenarios = pd.read_csv(
        REPORTS / "forecast_financial_scenarios.csv"
    )

    expected = (
        scenarios["forecast_orders"]
        * scenarios["variable_margin_per_order"]
        - scenarios["fixed_cost"]
    )

    np.testing.assert_allclose(
        expected,
        scenarios["contribution_margin"],
        atol=0.05,
        rtol=0
    )


# 17. Demand sensitivity

def test_demand_sensitivity():

    scenarios = pd.read_csv(
        REPORTS / "forecast_financial_scenarios.csv"
    ).sort_values("demand_change_pct")

    assert scenarios[
        "forecast_orders"
    ].is_monotonic_increasing

    assert scenarios[
        "contribution_margin"
    ].is_monotonic_increasing


# 18. Forecast benchmarks

def test_forecast_benchmarks(forecast):

    assert forecast["forecast_orders"].sum() == (
        pytest.approx(14317.54, abs=0.1)
    )

    assert forecast[
        "forecast_contribution_margin"
    ].sum() == pytest.approx(
        -332997.92,
        abs=1
    )
