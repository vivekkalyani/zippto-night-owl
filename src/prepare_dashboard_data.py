
"""
Zippto Night Owl
Dashboard Data Preparation
"""

from pathlib import Path
import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

DB = ROOT / "data/warehouse/zippto.duckdb"
OUTPUT = ROOT / "dashboard/data"

OUTPUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)

# Filterable analytical cube

cube = con.execute("""
    SELECT
        city,
        store_id,
        CAST(order_date AS DATE) AS order_date,
        launch_week,
        hour,
        hour_band,
        experiment_group,

        COUNT(*) AS orders,
        SUM(gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(refund_amount) AS refunds,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost,
        SUM(allocated_store_cost) AS store_cost,

        SUM(variable_contribution_margin)
            AS variable_margin,

        SUM(contribution_margin)
            AS contribution_margin,

        SUM(CASE WHEN on_time THEN 1 ELSE 0 END)
            AS on_time_orders

    FROM vw_order_profitability

    WHERE since_launch

    GROUP BY ALL

    ORDER BY order_date, city, hour
""").fetchdf()

cube.to_parquet(
    OUTPUT / "analytics_cube.parquet",
    index=False
)

# Anonymous customer-level frequency data
# Required for exact repeat-rate calculations.
# No original customer IDs are exported.

customers = con.execute("""
    WITH anonymous_users AS (

        SELECT
            customer_id,

            ROW_NUMBER() OVER (
                ORDER BY hash(customer_id), customer_id
            ) AS anonymous_id

        FROM dim_experiment

    )

    SELECT
        a.anonymous_id,
        o.city,
        o.launch_week,
        o.hour_band,
        o.experiment_group,
        COUNT(*) AS orders

    FROM fact_orders o

    JOIN anonymous_users a
        ON o.customer_id = a.customer_id

    WHERE o.since_launch

    GROUP BY ALL
""").fetchdf()

customers.to_parquet(
    OUTPUT / "customer_frequency.parquet",
    index=False
)

# Store-night ledger

ledger = con.execute("""
    SELECT *
    FROM fact_store_nights
    ORDER BY night_date, city, store_id
""").fetchdf()

ledger.to_parquet(
    OUTPUT / "store_night_ledger.parquet",
    index=False
)

# Validation

assert cube["orders"].sum() == 173726

assert customers["orders"].sum() == 173726

assert cube.loc[
    cube["hour_band"].eq("Night"),
    "orders"
].sum() == 29343

assert np.isclose(
    cube["store_cost"].sum()
    + ledger["idle_store_cost"].sum(),
    2060800,
    atol=0.01,
    rtol=0
)

assert np.isclose(
    cube["contribution_margin"].sum()
    - ledger["idle_store_cost"].sum(),
    14030313.76 - 631513.43,
    atol=0.10,
    rtol=0
)

print("\nDASHBOARD DATA PREPARATION")

for path in sorted(OUTPUT.glob("*.parquet")):

    size_mb = path.stat().st_size / 1024**2

    print(
        f"{path.name}: {size_mb:.2f} MB"
    )

print("\nAnalytical cube rows:", len(cube))

print(
    "Customer frequency rows:",
    len(customers)
)

print("Store-night rows:", len(ledger))

print("\nDASHBOARD DATA VALIDATION: PASS")

con.close()
