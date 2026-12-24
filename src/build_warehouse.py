
"""
Zippto Night Owl
Analytical Data Warehouse
Requirement: M2 - Unit Economics
"""

from pathlib import Path
import duckdb
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
WAREHOUSE = ROOT / "data" / "warehouse"

WAREHOUSE.mkdir(parents=True, exist_ok=True)

DB_PATH = WAREHOUSE / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH))

# 1. Load cleaned tables

tables = [
    "fact_orders",
    "fact_refunds",
    "dim_customers",
    "dim_stores",
    "dim_riders",
    "dim_experiment"
]

print("\nLOADING WAREHOUSE TABLES")

for table in tables:

    path = str(PROCESSED / f"{table}.parquet")

    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT *
        FROM read_parquet(?)
    """, [path])

    count = con.execute(
    f"SELECT COUNT(*) FROM {table}"
).fetchall()[0][0]

    print(f"{table}: {count:,} rows")

# 2. Load cost configuration

with open(RAW / "cost_sheet.json") as file:
    costs = json.load(file)

cost_config = pd.DataFrame([{
    "gross_margin_on_goods":
        costs["gross_margin_on_goods"],
    "packaging_cost_per_order":
        costs["packaging_cost_per_order"],
    "night_store_cost":
        costs["night_store_cost_per_store_per_night_inr"]
}])

con.register("cost_config_df", cost_config)

con.execute("""
    CREATE OR REPLACE TABLE dim_cost_config AS
    SELECT * FROM cost_config_df
""")

rider_costs = pd.read_csv(
    RAW / "cost_rider_by_hour.csv"
)

assert len(rider_costs) == 24
assert rider_costs["hour"].is_unique
assert set(rider_costs["hour"]) == set(range(24))
assert rider_costs["rider_cost_per_order"].ge(0).all()

con.register("rider_cost_df", rider_costs)

con.execute("""
    CREATE OR REPLACE TABLE dim_hourly_cost AS
    SELECT * FROM rider_cost_df
""")

# 3. Calculate order-level economics
# Fixed store costs are handled separately.

con.execute("""
    CREATE OR REPLACE VIEW vw_order_economics AS

    SELECT
        o.*,

        c.gross_margin_on_goods
            * (o.gmv - o.discount)
            + o.delivery_fee AS net_revenue,

        h.rider_cost_per_order AS rider_cost,

        c.packaging_cost_per_order AS packaging_cost,

        (
            c.gross_margin_on_goods
            * (o.gmv - o.discount)
            + o.delivery_fee
            - h.rider_cost_per_order
            - c.packaging_cost_per_order
        ) AS variable_contribution_margin

    FROM fact_orders o

    JOIN dim_hourly_cost h
        ON o.hour = h.hour

    CROSS JOIN dim_cost_config c
""")

# 4. Create complete store-night cost ledger
# Includes nights with zero delivered orders.

con.execute("""
    CREATE OR REPLACE TABLE fact_store_nights AS

    WITH calendar AS (

        SELECT CAST(day AS DATE) AS night_date

        FROM generate_series(
            DATE '2026-09-28',
            DATE '2026-11-22',
            INTERVAL 1 DAY
        ) AS t(day)

    ),

    night_orders AS (

        SELECT
            store_id,
            CAST(order_date AS DATE) AS night_date,
            COUNT(*) AS night_orders

        FROM fact_orders

        WHERE since_launch = TRUE
          AND hour_band = 'Night'

        GROUP BY 1, 2

    )

    SELECT
        s.store_id,
        s.city,
        cal.night_date,

        COALESCE(n.night_orders, 0)
            AS night_orders,

        c.night_store_cost AS fixed_cost,

        CASE
            WHEN COALESCE(n.night_orders, 0) = 0
            THEN c.night_store_cost
            ELSE 0
        END AS idle_store_cost

    FROM dim_stores s

    CROSS JOIN calendar cal
    CROSS JOIN dim_cost_config c

    LEFT JOIN night_orders n
        ON s.store_id = n.store_id
        AND cal.night_date = n.night_date

    WHERE s.night_enabled = TRUE
""")

# 5. Allocate fixed costs to active orders
# Idle costs remain in the store-night ledger.

con.execute("""
    CREATE OR REPLACE VIEW vw_order_profitability AS

    SELECT
        o.*,

        CASE
            WHEN o.hour_band = 'Night'
                AND o.since_launch
            THEN COALESCE(
                s.fixed_cost / NULLIF(s.night_orders, 0),
                0
            )
            ELSE 0
        END AS allocated_store_cost,

        o.variable_contribution_margin -

        CASE
            WHEN o.hour_band = 'Night'
                AND o.since_launch
            THEN COALESCE(
                s.fixed_cost / NULLIF(s.night_orders, 0),
                0
            )
            ELSE 0
        END AS contribution_margin

    FROM vw_order_economics o

    LEFT JOIN fact_store_nights s
        ON o.store_id = s.store_id
        AND CAST(o.order_date AS DATE) = s.night_date
""")

# 6. Validate warehouse

print("\nWAREHOUSE VALIDATION")

order_count = con.execute("""
    SELECT COUNT(*) FROM vw_order_profitability
""").fetchall()[0][0]

assert order_count == 316981

ledger = con.execute("""
    SELECT
        COUNT(*) AS store_nights,
        SUM(night_orders) AS covered_night_orders,
        COUNT(*) FILTER (
            WHERE night_orders = 0
        ) AS zero_order_store_nights,
        SUM(fixed_cost) AS total_fixed_cost,
        SUM(idle_store_cost) AS total_idle_cost
    FROM fact_store_nights
""").fetchdf()

print("\nSTORE-NIGHT COST LEDGER")
print(ledger.to_string(index=False))

assert ledger["store_nights"].iloc[0] == 896

assert ledger["total_fixed_cost"].iloc[0] == 2060800

# Check night orders not covered by enabled stores.

uncovered = con.execute("""
    SELECT COUNT(*)
    FROM fact_orders o
    LEFT JOIN fact_store_nights s
        ON o.store_id = s.store_id
        AND CAST(o.order_date AS DATE) = s.night_date
    WHERE o.since_launch
      AND o.hour_band = 'Night'
      AND s.store_id IS NULL
""").fetchall()[0][0]

print("Night orders without store-night match:", uncovered)

# Reconcile allocated and idle costs.

allocated_cost = con.execute("""
    SELECT SUM(allocated_store_cost)
    FROM vw_order_profitability
""").fetchall()[0][0]

idle_cost = float(
    ledger["total_idle_cost"].iloc[0]
)

assert abs(
    allocated_cost + idle_cost - 2060800
) < 0.01

print("Allocated store cost:", round(allocated_cost, 2))
print("Idle store cost:", round(idle_cost, 2))

print("\nWAREHOUSE OBJECTS")

print(con.execute("""
    SHOW TABLES
""").fetchdf().to_string(index=False))

con.close()

print("\nWAREHOUSE BUILT SUCCESSFULLY")
