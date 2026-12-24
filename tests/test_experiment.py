
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from statsmodels.stats.multitest import multipletests


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
WAREHOUSE = ROOT / "data/warehouse/zippto.duckdb"


@pytest.fixture(scope="module")
def connection():

    con = duckdb.connect(
        str(WAREHOUSE),
        read_only=True
    )

    yield con

    con.close()


@pytest.fixture(scope="module")
def groups():

    return pd.read_csv(
        REPORTS / "experiment_group_summary.csv"
    ).set_index("experiment_group")


@pytest.fixture(scope="module")
def statistics():

    return pd.read_csv(
        REPORTS / "experiment_statistical_tests.csv"
    ).set_index("metric")


@pytest.fixture(scope="module")
def weekly():

    return pd.read_csv(
        REPORTS / "experiment_weekly_effect.csv"
    )


# 1. Assignment population

def test_assignment_population(connection):

    count, unique_users = connection.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT customer_id)
        FROM dim_experiment
    """).fetchall()[0]

    assert count == unique_users == 42000


# 2. Experiment groups

def test_valid_experiment_groups(groups):

    assert set(groups.index) == {
        "control",
        "free_delivery"
    }


# 3. Assignment counts

def test_assignment_counts(connection, groups):

    actual = connection.execute("""
        SELECT
            experiment_group,
            COUNT(*) AS users
        FROM dim_experiment
        GROUP BY experiment_group
    """).fetchdf().set_index("experiment_group")

    for group in groups.index:

        assert groups.loc[
            group, "assigned_users"
        ] == actual.loc[group, "users"]


# 4. Night order reconciliation

def test_night_order_reconciliation(
    connection,
    groups
):

    actual = connection.execute("""
        SELECT
            experiment_group,
            COUNT(*) AS orders
        FROM fact_orders
        WHERE since_launch = TRUE
          AND hour_band = 'Night'
        GROUP BY experiment_group
    """).fetchdf().set_index("experiment_group")

    for group in groups.index:

        assert groups.loc[
            group, "night_orders"
        ] == actual.loc[group, "orders"]


# 5. Conversion formula

def test_conversion_formula(groups):

    expected = (
        groups["night_buyers"]
        / groups["assigned_users"]
        * 100
    )

    np.testing.assert_allclose(
        expected,
        groups["conversion_pct"],
        atol=0.00001,
        rtol=0
    )


# 6. Orders per assigned user

def test_frequency_formula(groups):

    expected = (
        groups["night_orders"]
        / groups["assigned_users"]
    )

    np.testing.assert_allclose(
        expected,
        groups["night_orders_per_user"],
        atol=0.000001,
        rtol=0
    )


# 7. Treatment frequency lift

def test_frequency_lift(groups):

    control = groups.loc[
        "control", "night_orders_per_user"
    ]

    treatment = groups.loc[
        "free_delivery", "night_orders_per_user"
    ]

    lift = (treatment / control - 1) * 100

    assert lift == pytest.approx(
        14.85,
        abs=0.01
    )


# 8. Pre-launch balance

def test_prelaunch_balance():

    balance = pd.read_csv(
        REPORTS / "experiment_balance.csv"
    )

    assert (
        balance["standardised_mean_difference"]
        .abs()
        .lt(0.1)
        .all()
    )


# 9. Treatment effect calculations

def test_absolute_effect_formula(statistics):

    expected = (
        statistics["treatment_mean"]
        - statistics["control_mean"]
    )

    np.testing.assert_allclose(
        expected,
        statistics["absolute_effect"],
        atol=0.00001,
        rtol=0
    )


# 10. Confidence interval validity

def test_confidence_intervals(statistics):

    assert (
        statistics["ci_lower"]
        <= statistics["absolute_effect"]
    ).all()

    assert (
        statistics["ci_upper"]
        >= statistics["absolute_effect"]
    ).all()


# 11. Valid p-values

def test_p_value_range(statistics):

    assert statistics["p_value"].between(
        0, 1
    ).all()

    assert statistics["holm_adjusted_p"].between(
        0, 1
    ).all()


# 12. Holm correction

def test_holm_correction(statistics):

    rejected, adjusted, _, _ = multipletests(
        statistics["p_value"],
        alpha=0.05,
        method="holm"
    )

    np.testing.assert_allclose(
        adjusted,
        statistics["holm_adjusted_p"],
        atol=0.00001,
        rtol=0
    )

    np.testing.assert_array_equal(
        rejected,
        statistics["significant_after_holm"]
    )


# 13. Frequency effect significance

def test_frequency_significance(statistics):

    result = statistics.loc["night_orders"]

    assert result["absolute_effect"] > 0

    assert result["ci_lower"] > 0

    assert result["holm_adjusted_p"] < 0.05


# 14. Negative financial impact

def test_negative_variable_margin_effect(statistics):

    result = statistics.loc[
        "night_variable_margin"
    ]

    assert result["absolute_effect"] < 0

    assert result["ci_upper"] < 0

    assert result["holm_adjusted_p"] < 0.05


# 15. Conversion significance

def test_conversion_not_significant(statistics):

    result = statistics.loc[
        "night_conversion"
    ]

    assert result["holm_adjusted_p"] >= 0.05


# 16. Bootstrap validation

def test_bootstrap_intervals():

    results = pd.read_csv(
        REPORTS / "experiment_ratio_bootstrap.csv"
    )

    assert len(results) == 3

    assert results[
        "bootstrap_iterations"
    ].eq(2000).all()

    assert (
        results["ci_lower"]
        <= results["absolute_effect"]
    ).all()

    assert (
        results["ci_upper"]
        >= results["absolute_effect"]
    ).all()


# 17. AOV significance

def test_aov_not_significant():

    results = pd.read_csv(
        REPORTS / "experiment_ratio_bootstrap.csv"
    ).set_index("metric")

    aov = results.loc["night_aov"]

    assert aov["ci_lower"] <= 0

    assert aov["ci_upper"] >= 0


# 18. Weekly experiment coverage

def test_weekly_coverage(weekly):

    assert len(weekly) == 8

    assert set(weekly["launch_week"]) == set(
        range(1, 9)
    )


# 19. Novelty effect

def test_novelty_effect():

    result = pd.read_csv(
        REPORTS / "experiment_novelty_test.csv"
    ).iloc[0]

    assert result["absolute_effect"] < 0

    assert result["ci_upper"] < 0

    assert result["p_value"] < 0.05


# 20. Daytime spillover

def test_daytime_spillover(statistics):

    for metric in ["day_orders", "day_margin"]:

        result = statistics.loc[metric]

        assert result["holm_adjusted_p"] >= 0.05

        assert result["ci_lower"] <= 0

        assert result["ci_upper"] >= 0
