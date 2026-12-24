
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data/warehouse/zippto.duckdb"
REPORTS = ROOT / "reports"
DASHBOARD = ROOT / "dashboard/data"


@pytest.fixture(scope="module")
def connection():

    con = duckdb.connect(
        str(WAREHOUSE),
        read_only=True
    )

    yield con

    con.close()


@pytest.fixture(scope="module")
def economics():

    return pd.read_csv(
        REPORTS / "unit_economics_day_vs_night.csv"
    ).set_index("hour_band")


@pytest.fixture(scope="module")
def city_economics():

    return pd.read_csv(
        REPORTS / "unit_economics_by_city.csv"
    )


def scalar(connection, query):

    return connection.execute(query).fetchall()[0][0]


# 1. Validate net revenue formula

def test_net_revenue_formula(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_order_economics
        WHERE ABS(
            net_revenue -
            (0.22 * (gmv - discount) + delivery_fee)
        ) > 0.000001
    """)

    assert errors == 0


# 2. Validate packaging costs

def test_packaging_cost(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_order_economics
        WHERE ABS(packaging_cost - 7.0) > 0.000001
    """)

    assert errors == 0


# 3. Validate hourly rider costs

def test_hourly_rider_cost(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_order_economics o
        LEFT JOIN dim_hourly_cost h
            ON o.hour = h.hour
        WHERE h.hour IS NULL
           OR ABS(
               o.rider_cost - h.rider_cost_per_order
           ) > 0.000001
    """)

    assert errors == 0


# 4. Validate variable contribution margin

def test_variable_margin_formula(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_order_economics
        WHERE ABS(
            variable_contribution_margin -
            (net_revenue - rider_cost - packaging_cost)
        ) > 0.000001
    """)

    assert errors == 0


# 5. Validate store-night ledger size

def test_store_night_count(connection):

    count = scalar(connection, """
        SELECT COUNT(*)
        FROM fact_store_nights
    """)

    assert count == 16 * 56


# 6. Validate unique store-night records

def test_unique_store_nights(connection):

    duplicates = scalar(connection, """
        SELECT COUNT(*)
        FROM (
            SELECT store_id, night_date
            FROM fact_store_nights
            GROUP BY store_id, night_date
            HAVING COUNT(*) > 1
        )
    """)

    assert duplicates == 0


# 7. Validate fixed store cost

def test_fixed_store_cost(connection):

    cost = scalar(connection, """
        SELECT SUM(fixed_cost)
        FROM fact_store_nights
    """)

    assert cost == pytest.approx(
        16 * 56 * 2300,
        abs=0.01
    )


# 8. Validate night order coverage

def test_store_night_order_coverage(connection):

    ledger_orders = scalar(connection, """
        SELECT SUM(night_orders)
        FROM fact_store_nights
    """)

    actual_orders = scalar(connection, """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE since_launch = TRUE
          AND hour_band = 'Night'
    """)

    assert ledger_orders == actual_orders


# 9. Validate idle store costs

def test_idle_store_cost(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM fact_store_nights
        WHERE ABS(
            idle_store_cost -
            CASE
                WHEN night_orders = 0 THEN fixed_cost
                ELSE 0
            END
        ) > 0.000001
    """)

    assert errors == 0


# 10. Validate total fixed-cost allocation

def test_store_cost_allocation(connection):

    allocated = scalar(connection, """
        SELECT SUM(allocated_store_cost)
        FROM vw_order_profitability
        WHERE since_launch = TRUE
    """)

    idle = scalar(connection, """
        SELECT SUM(idle_store_cost)
        FROM fact_store_nights
    """)

    fixed = scalar(connection, """
        SELECT SUM(fixed_cost)
        FROM fact_store_nights
    """)

    assert allocated + idle == pytest.approx(
        fixed,
        abs=0.01
    )


# 11. Ensure daytime orders have no night cost

def test_daytime_store_cost(connection):

    cost = scalar(connection, """
        SELECT SUM(allocated_store_cost)
        FROM vw_order_profitability
        WHERE hour_band = 'Day'
    """)

    assert cost == pytest.approx(0, abs=0.01)


# 12. Ensure pre-launch orders have no night cost

def test_prelaunch_store_cost(connection):

    cost = scalar(connection, """
        SELECT SUM(allocated_store_cost)
        FROM vw_order_profitability
        WHERE since_launch = FALSE
    """)

    assert cost == pytest.approx(0, abs=0.01)


# 13. Validate contribution margin formula

def test_contribution_margin_formula(connection):

    errors = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_order_profitability
        WHERE ABS(
            contribution_margin -
            (
                variable_contribution_margin
                - allocated_store_cost
            )
        ) > 0.000001
    """)

    assert errors == 0


# 14. Validate report-level net GMV

def test_report_net_gmv(economics):

    expected = (
        economics["gross_gmv"]
        - economics["refunds"]
    )

    np.testing.assert_allclose(
        expected,
        economics["net_gmv"],
        atol=0.05,
        rtol=0
    )


# 15. Validate total operating costs

def test_report_operating_costs(economics):

    expected = (
        economics["rider_cost"]
        + economics["packaging_cost"]
        + economics["store_cost"]
    )

    np.testing.assert_allclose(
        expected,
        economics["total_operating_cost"],
        atol=0.05,
        rtol=0
    )


# 16. Validate report contribution margin

def test_report_contribution_margin(economics):

    expected = (
        economics["net_revenue"]
        - economics["total_operating_cost"]
    )

    np.testing.assert_allclose(
        expected,
        economics["contribution_margin"],
        atol=0.05,
        rtol=0
    )


# 17. Validate weighted margin per order

def test_margin_per_order(economics):

    expected = (
        economics["contribution_margin"]
        / economics["orders"]
    )

    np.testing.assert_allclose(
        expected,
        economics["margin_per_order"],
        atol=0.01,
        rtol=0
    )


# 18. Validate city-to-portfolio reconciliation

def test_city_portfolio_reconciliation(
    economics,
    city_economics
):

    columns = [
        "orders",
        "gross_gmv",
        "net_gmv",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "store_cost",
        "contribution_margin"
    ]

    for column in columns:

        assert city_economics[column].sum() == (
            pytest.approx(
                economics[column].sum(),
                abs=0.05,
                rel=0
            )
        )


# 19. Validate dashboard order totals

def test_dashboard_order_reconciliation(economics):

    cube = pd.read_parquet(
        DASHBOARD / "analytics_cube.parquet"
    )

    assert cube["orders"].sum() == (
        economics["orders"].sum()
    )


# 20. Validate dashboard financial totals

def test_dashboard_financial_reconciliation(
    economics,
    connection
):

    cube = pd.read_parquet(
        DASHBOARD / "analytics_cube.parquet"
    )

    columns = [
        "gross_gmv",
        "net_gmv",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "store_cost",
        "contribution_margin"
    ]

    idle = scalar(connection, """
        SELECT SUM(idle_store_cost)
        FROM fact_store_nights
    """)

    for column in columns:

        actual = cube[column].sum()

        if column == "store_cost":
            actual += idle

        elif column == "contribution_margin":
            actual -= idle

        expected = economics[column].sum()

        assert actual == pytest.approx(
            expected,
            abs=0.10,
            rel=0
        ), f"Financial mismatch: {column}"
