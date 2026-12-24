
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
experiment = pd.read_csv(RAW / "experiment_assignment.csv")

def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

section("1. ORDER STATUS")
print(orders["status"].value_counts(dropna=False))

section("2. CITY SPELLING VARIATIONS")
print(orders["city"].value_counts(dropna=False))

section("3. SOURCE SYSTEMS")
print(orders["source_system"].value_counts())

section("4. TIMESTAMP FORMATS")
utc_mask = orders["created_at"].str.endswith("Z", na=False)
print("Raw timestamps ending in Z:", utc_mask.sum())
print("Other timestamps:", (~utc_mask).sum())

print("\nTimestamp examples by source:")
print(
    orders.groupby("source_system")["created_at"]
    .head(3).to_string(index=False)
)

section("5. DUPLICATE ANALYSIS")
print("Exact duplicates:", orders.duplicated().sum())
print("Repeated order IDs:", orders["order_id"].duplicated().sum())
print("Unique order IDs:", orders["order_id"].nunique())

dedup = orders.drop_duplicates()
print(
    "Repeated IDs after exact deduplication:",
    dedup["order_id"].duplicated().sum()
)

section("6. NEGATIVE GMV AND REFUNDS")
negative = orders[orders["gmv"] < 0]
print("Negative GMV rows:", len(negative))
print(negative["status"].value_counts())

print("\nNegative row examples:")
print(negative.head(5).to_string(index=False))

section("7. TEST ORDERS")
print(orders["is_test"].value_counts(dropna=False))

section("8. MISSING DELIVERY DURATION")
print(
    orders.groupby("status")["delivered_minutes"]
    .agg(
        total_rows="size",
        missing=lambda x: x.isna().sum()
    )
)

section("9. FINANCIAL FIELD VALIDATION")
for column in ["gmv", "discount", "delivery_fee"]:
    print(f"\n{column}:")
    print(orders[column].describe())
    print("Negative values:", (orders[column] < 0).sum())

section("10. REFERENTIAL INTEGRITY")
for key, dimension in [
    ("customer_id", customers),
    ("store_id", stores),
    ("rider_id", riders)
]:
    print(
        f"Unmatched {key}:",
        (~orders[key].isin(dimension[key])).sum()
    )
    print(
        f"Duplicate dimension {key}:",
        dimension[key].duplicated().sum()
    )

section("11. EXPERIMENT ASSIGNMENT")
print(experiment["experiment_group"].value_counts())
print(
    "Duplicate assignments:",
    experiment["customer_id"].duplicated().sum()
)
print(
    "Customers without assignment:",
    (~customers["customer_id"].isin(
        experiment["customer_id"]
    )).sum()
)
print(experiment["assigned_at"].value_counts())

section("12. NIGHT-ENABLED STORES")
print(pd.crosstab(stores["city"], stores["night_enabled"]))

section("13. DELIVERY TIME VALIDATION")
print("Negative delivery times:",
      (orders["delivered_minutes"] < 0).sum())
print("Invalid promised minutes:",
      (orders["promised_minutes"] <= 0).sum())

section("INVESTIGATION COMPLETE")
