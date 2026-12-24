
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")

print("=" * 70)
print("DUPLICATE AND REFUND AUDIT")
print("=" * 70)

# 1. Remove exact duplicates temporarily
df = orders.drop_duplicates().copy()

print("\n1. ROW COUNTS")
print("Raw rows:", len(orders))
print("After exact deduplication:", len(df))

# 2. Investigate remaining duplicate IDs
duplicates = df[
    df.duplicated("order_id", keep=False)
].sort_values("order_id")

print("\n2. REPEATED ORDER IDs")
print("Affected rows:", len(duplicates))
print("Affected IDs:", duplicates["order_id"].nunique())

print("\nDuplicate status combinations:")
print(
    duplicates.groupby("order_id")["status"]
    .agg(lambda x: ", ".join(sorted(set(x))))
    .value_counts()
)

print("\nSample conflicting records:")
print(duplicates.head(20).to_string(index=False))

# 3. Identify which columns differ
print("\n3. COLUMNS DIFFERING WITHIN REPEATED IDs")

if not duplicates.empty:
    differences = (
        duplicates.groupby("order_id")
        .nunique(dropna=False)
        .gt(1)
        .sum()
        .sort_values(ascending=False)
    )
    print(differences)

# 4. Inspect test orders
print("\n4. TEST ORDER VALIDATION")
unmatched = ~df["customer_id"].isin(
    customers["customer_id"]
)

print("Test rows after exact dedup:", df["is_test"].sum())
print("Unmatched non-test customers:",
      (unmatched & ~df["is_test"]).sum())
print("Test orders with valid customers:",
      (~unmatched & df["is_test"]).sum())

# 5. Separate refunds and delivered orders
valid = df[~df["is_test"]].copy()

refunds = valid[
    valid["status"].eq("REFUNDED")
].copy()

delivered = valid[
    valid["status"].eq("DELIVERED")
].copy()

# 6. Extract original order IDs
refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

print("\n5. REFUND RECONCILIATION")
print("Refund rows:", len(refunds))
print("Unique refund IDs:", refunds["order_id"].nunique())

print("Refunds ending in -R:",
      refunds["order_id"].str.endswith("-R").sum())

print("Unmatched refund rows:",
      (~refunds["original_order_id"].isin(
          delivered["order_id"]
      )).sum())

print("Original orders with refunds:",
      refunds["original_order_id"].nunique())

print("\nRefund value:", round(-refunds["gmv"].sum(), 2))

# 7. Validate source system and timestamps
print("\n6. TIMESTAMP VALIDATION")

print(pd.crosstab(
    orders["source_system"],
    orders["created_at"].str.endswith("Z"),
    rownames=["Source"],
    colnames=["UTC suffix"]
))

# 8. City mapping validation
print("\n7. CITY VALIDATION")

city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

mapped = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

print("Unmapped cities:", mapped.isna().sum())
print("City values requiring changes:",
      (orders["city"] != mapped).sum())
print(mapped.value_counts())

print("\nAUDIT COMPLETED")
