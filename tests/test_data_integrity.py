
from pathlib import Path
import json

import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"


@pytest.fixture(scope="module")
def orders():
    return pd.read_parquet(
        DATA / "fact_orders.parquet"
    )


@pytest.fixture(scope="module")
def summary():
    return json.loads(
        (REPORTS / "cleaning_summary.json").read_text()
    )


def test_transaction_reconciliation(summary):

    expected = (
        summary["raw_rows"]
        - summary["total_duplicates_removed"]
        - summary["test_orders_removed"]
        - summary["cancelled_orders"]
        - summary["refund_rows_reconciled"]
    )

    assert expected == summary["delivered_orders"]


def test_delivered_order_count(orders, summary):
    assert len(orders) == summary["delivered_orders"]


def test_unique_order_ids(orders):
    assert orders["order_id"].is_unique


def test_delivered_status(orders):
    assert orders["status"].eq("DELIVERED").all()


def test_no_test_transactions(orders):
    assert not orders["is_test"].any()


def test_valid_cities(orders):

    expected = {
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad"
    }

    assert set(orders["city"].unique()) == expected


def test_valid_timestamps(orders):

    timestamps = pd.to_datetime(
        orders["created_at_ist"]
    )

    assert timestamps.notna().all()

    assert timestamps.min() >= pd.Timestamp(
        "2026-08-03"
    )

    assert timestamps.max() < pd.Timestamp(
        "2026-11-23"
    )


def test_night_classification(orders):

    expected = orders["hour"].between(0, 3)

    actual = orders["hour_band"].eq("Night")

    assert expected.eq(actual).all()


def test_launch_classification(orders):

    timestamps = pd.to_datetime(
        orders["created_at_ist"]
    )

    expected = timestamps >= pd.Timestamp(
        "2026-09-28"
    )

    assert expected.eq(
        orders["since_launch"]
    ).all()


def test_valid_delivery_durations(orders):

    assert orders["delivered_minutes"].notna().all()

    assert orders["delivered_minutes"].ge(0).all()

    assert orders["promised_minutes"].gt(0).all()


def test_nonnegative_financial_values(orders):

    columns = [
        "gmv",
        "discount",
        "delivery_fee",
        "refund_amount",
        "net_gmv"
    ]

    assert orders[columns].ge(0).all().all()


def test_refund_reconciliation(orders):

    expected = (
        orders["gmv"] - orders["refund_amount"]
    )

    assert expected.round(2).eq(
        orders["net_gmv"].round(2)
    ).all()


def test_customer_foreign_keys(orders):

    customers = pd.read_parquet(
        DATA / "dim_customers.parquet"
    )

    assert orders["customer_id"].isin(
        customers["customer_id"]
    ).all()


def test_store_foreign_keys(orders):

    stores = pd.read_parquet(
        DATA / "dim_stores.parquet"
    )

    assert orders["store_id"].isin(
        stores["store_id"]
    ).all()


def test_rider_foreign_keys(orders):

    riders = pd.read_parquet(
        DATA / "dim_riders.parquet"
    )

    assert orders["rider_id"].isin(
        riders["rider_id"]
    ).all()


def test_experiment_assignment(orders):

    assert orders["experiment_group"].isin(
        ["control", "free_delivery"]
    ).all()


def test_post_launch_orders(orders, summary):

    actual = orders["since_launch"].sum()

    assert actual == summary["since_launch_orders"]


def test_post_launch_night_orders(orders, summary):

    actual = (
        orders["since_launch"]
        & orders["hour_band"].eq("Night")
    ).sum()

    assert actual == summary["since_launch_night_orders"]
