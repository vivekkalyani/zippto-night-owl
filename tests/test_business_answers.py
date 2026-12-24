
from pathlib import Path
import json

import duckdb
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]

WAREHOUSE = ROOT / "data/warehouse/zippto.duckdb"
REPORTS = ROOT / "reports"

ANSWERS = pd.read_csv(
    REPORTS / "business_answers.csv"
).set_index("question_id")


@pytest.fixture(scope="module")
def connection():

    con = duckdb.connect(
        str(WAREHOUSE),
        read_only=True
    )

    yield con

    con.close()


def compare_records(actual, expected):

    assert len(actual) == len(expected)

    for actual_row, expected_row in zip(
        actual, expected
    ):

        assert set(actual_row) == set(expected_row)

        for key, value in expected_row.items():

            if isinstance(value, (int, float)):

                assert actual_row[key] == pytest.approx(
                    value,
                    abs=0.02,
                    rel=0.000001
                ), f"Mismatch in {key}"

            else:

                assert actual_row[key] == value


def test_all_questions_present():

    expected = {
        f"Q{i}" for i in range(1, 13)
    }

    assert set(ANSWERS.index) == expected

    assert ANSWERS.index.is_unique

    assert ANSWERS["sql_query"].notna().all()

    assert ANSWERS["answer"].notna().all()


@pytest.mark.parametrize(
    "question_id",
    [f"Q{i}" for i in range(1, 13)]
)
def test_sql_answer_reproducibility(
    connection,
    question_id
):

    row = ANSWERS.loc[question_id]

    expected = json.loads(row["answer"])

    actual = connection.execute(
        row["sql_query"]
    ).fetchdf().to_dict("records")

    compare_records(actual, expected)


def test_delivered_orders_benchmark(connection):

    actual = connection.execute("""
        SELECT COUNT(*)
        FROM fact_orders
    """).fetchall()[0][0]

    assert actual == 316981


def test_night_share_benchmark(connection):

    actual = connection.execute("""
        SELECT
            100.0 * COUNT(*) FILTER (
                WHERE hour_band = 'Night'
            ) / COUNT(*)
        FROM fact_orders
        WHERE since_launch = TRUE
    """).fetchall()[0][0]

    assert actual == pytest.approx(
        16.89,
        abs=0.01
    )


def test_night_repeat_rate_benchmark(connection):

    actual = connection.execute("""
        WITH frequency AS (
            SELECT
                customer_id,
                COUNT(*) AS orders
            FROM fact_orders
            WHERE since_launch = TRUE
              AND hour_band = 'Night'
            GROUP BY customer_id
        )

        SELECT
            100.0 * COUNT(*) FILTER (
                WHERE orders >= 2
            ) / COUNT(*)
        FROM frequency
    """).fetchall()[0][0]

    assert actual == pytest.approx(
        85.72,
        abs=0.01
    )


def test_duplicate_count_benchmark():

    summary = json.loads(
        (REPORTS / "cleaning_summary.json").read_text()
    )

    assert summary["total_duplicates_removed"] == 3702


def test_utc_count_benchmark():

    summary = json.loads(
        (REPORTS / "cleaning_summary.json").read_text()
    )

    assert summary["raw_utc_rows"] == 102224


def test_experiment_lift_benchmark(connection):

    result = connection.execute("""
        WITH frequency AS (
            SELECT
                e.customer_id,
                e.experiment_group,
                COUNT(o.order_id) AS night_orders

            FROM dim_experiment e

            LEFT JOIN fact_orders o
                ON e.customer_id = o.customer_id
                AND o.since_launch = TRUE
                AND o.hour_band = 'Night'

            GROUP BY
                e.customer_id,
                e.experiment_group
        )

        SELECT
            experiment_group,
            AVG(night_orders) AS orders_per_user

        FROM frequency

        GROUP BY experiment_group
    """).fetchdf()

    result = result.set_index("experiment_group")

    control = result.loc[
        "control", "orders_per_user"
    ]

    treatment = result.loc[
        "free_delivery", "orders_per_user"
    ]

    lift = (treatment / control - 1) * 100

    assert lift == pytest.approx(
        14.85,
        abs=0.01
    )
