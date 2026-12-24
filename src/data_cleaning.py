
"""
Zippto Night Owl
Data Cleaning and Transformation Pipeline

Purpose:
    Convert raw transaction data into validated,
    analysis-ready delivered orders.

Requirement: M1 - Data Quality
"""

from pathlib import Path
import pandas as pd
import numpy as np
import json

# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")
TIMEZONE = "Asia/Kolkata"

audit = []


def log_audit(issue, before, after, action, removed=0):
    audit.append({
        "issue": issue,
        "affected_before": int(before),
        "affected_after": int(after),
        "rows_removed": int(removed),
        "resolution": action
    })

    print(f"{issue}: {before:,} -> {after:,}")


# ==================================================
# 2. LOAD RAW DATA
# ==================================================

print("\nLOADING RAW DATA")

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

raw_count = len(orders)

print(f"Raw transaction rows: {raw_count:,}")

raw_utc_count = int(
    orders["created_at"].str.endswith("Z").sum()
)

# ==================================================
# 3. STANDARDISE CITY NAMES
# ==================================================

print("\nSTANDARDISING CITY NAMES")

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


def standardise_city(series):
    return (
        series.str.strip()
        .str.lower()
        .map(city_map)
    )


mapped_raw_city = standardise_city(orders["city"])

assert mapped_raw_city.notna().all(), (
    "Unmapped city values detected"
)

raw_city_changes = int(
    orders["city"].ne(mapped_raw_city).sum()
)

# ==================================================
# 4. REMOVE EXACT DUPLICATES
# ==================================================

print("\nREMOVING EXACT DUPLICATES")

exact_duplicates = int(orders.duplicated().sum())

df = orders.drop_duplicates().copy()

log_audit(
    "Exact duplicate rows",
    exact_duplicates,
    0,
    "Removed identical raw records",
    exact_duplicates
)

df["city"] = standardise_city(df["city"])

log_audit(
    "Nonstandard city values",
    raw_city_changes,
    0,
    "Mapped city aliases to four canonical cities"
)

for dimension in [customers, stores, riders]:
    dimension["city"] = standardise_city(
        dimension["city"]
    )

# ==================================================
# 5. NORMALISE TIMESTAMPS TO IST
# ==================================================

print("\nNORMALISING TIMESTAMPS")

utc_mask = df["created_at"].str.endswith("Z")

assert (
    utc_mask == df["source_system"].eq("legacy_pos")
).all(), "Unexpected timestamp/source mismatch"

df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns]"
)

# UTC timestamps: convert to IST
df.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        df.loc[utc_mask, "created_at"],
        utc=True,
        errors="raise"
    )
    .dt.tz_convert(TIMEZONE)
    .dt.tz_localize(None)
)

# App timestamps: already IST
df.loc[~utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        df.loc[~utc_mask, "created_at"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    )
)

assert df["created_at_ist"].notna().all()

log_audit(
    "Raw UTC timestamps",
    raw_utc_count,
    0,
    "Converted UTC to IST; preserved local app time"
)

# ==================================================
# 6. REMOVE LOGICAL DUPLICATES
# ==================================================

print("\nVALIDATING LOGICAL DUPLICATES")

duplicate_rows = df[
    df.duplicated("order_id", keep=False)
]

# Raw timestamp and source are provenance fields.
# All business fields must agree after normalisation.

comparison_columns = [
    column for column in df.columns
    if column not in [
        "order_id",
        "created_at",
        "source_system"
    ]
]

conflicts = (
    duplicate_rows
    .groupby("order_id")[comparison_columns]
    .nunique(dropna=False)
    .gt(1)
    .any(axis=1)
)

conflicting_ids = conflicts[conflicts].index

if len(conflicting_ids) > 0:

    duplicate_rows[
        duplicate_rows["order_id"].isin(
            conflicting_ids
        )
    ].to_csv(
        PROCESSED / "duplicate_conflicts.csv",
        index=False
    )

    raise ValueError(
        f"{len(conflicting_ids)} conflicting order IDs "
        "require investigation."
    )

logical_duplicates = int(
    df.duplicated("order_id").sum()
)

# Prefer app records for consistent provenance.
# This does not change verified business values.

df["source_priority"] = (
    df["source_system"]
    .map({"app": 0, "legacy_pos": 1})
)

df = (
    df.sort_values(
        ["order_id", "source_priority"],
        kind="stable"
    )
    .drop_duplicates("order_id", keep="first")
    .drop(columns="source_priority")
    .copy()
)

log_audit(
    "Logical duplicate rows",
    logical_duplicates,
    0,
    "Validated equivalent business fields after "
    "city and timestamp normalisation",
    logical_duplicates
)

total_duplicates = (
    exact_duplicates + logical_duplicates
)

assert df["order_id"].is_unique

# ==================================================
# 7. EXCLUDE TEST ORDERS
# ==================================================

print("\nEXCLUDING TEST ORDERS")

test_count = int(df["is_test"].sum())

df = df[~df["is_test"]].copy()

log_audit(
    "Test orders after deduplication",
    test_count,
    0,
    "Excluded records flagged as test orders",
    test_count
)

# ==================================================
# 8. VALIDATE REFERENTIAL INTEGRITY
# ==================================================

print("\nVALIDATING DIMENSION KEYS")

for key, dimension in [
    ("customer_id", customers),
    ("store_id", stores),
    ("rider_id", riders)
]:

    assert dimension[key].is_unique

    unmatched = int(
        (~df[key].isin(dimension[key])).sum()
    )

    assert unmatched == 0, (
        f"Unmatched {key}: {unmatched}"
    )

    print(f"{key}: PASS")

assert experiment["customer_id"].is_unique

assert set(customers["customer_id"]) == set(
    experiment["customer_id"]
)

# ==================================================
# 9. SEPARATE TRANSACTION TYPES
# ==================================================

print("\nSEPARATING TRANSACTION TYPES")

assert df["status"].isin([
    "DELIVERED",
    "REFUNDED",
    "CANCELLED"
]).all()

delivered = df[
    df["status"].eq("DELIVERED")
].copy()

refunds = df[
    df["status"].eq("REFUNDED")
].copy()

cancelled = df[
    df["status"].eq("CANCELLED")
].copy()

assert refunds["gmv"].lt(0).all()
assert delivered["gmv"].ge(0).all()

log_audit(
    "Cancelled orders",
    len(cancelled),
    0,
    "Excluded from delivered-order fact table"
)

# ==================================================
# 10. RECONCILE REFUNDS
# ==================================================

print("\nRECONCILING REFUNDS")

assert refunds["order_id"].str.endswith("-R").all()

refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

refunds["refund_amount"] = -refunds["gmv"]

unmatched_refunds = int(
    (~refunds["original_order_id"].isin(
        delivered["order_id"]
    )).sum()
)

assert unmatched_refunds == 0, (
    "Unmatched refund records detected"
)

refund_summary = (
    refunds.groupby(
        "original_order_id",
        as_index=False
    )
    .agg(
        refund_amount=("refund_amount", "sum"),
        refund_count=("order_id", "count")
    )
    .rename(
        columns={"original_order_id": "order_id"}
    )
)

delivered = delivered.merge(
    refund_summary,
    on="order_id",
    how="left",
    validate="one_to_one"
)

delivered["refund_amount"] = (
    delivered["refund_amount"].fillna(0)
)

delivered["refund_count"] = (
    delivered["refund_count"]
    .fillna(0)
    .astype(int)
)

delivered["net_gmv"] = (
    delivered["gmv"] -
    delivered["refund_amount"]
).round(2)

assert np.isclose(
    delivered["refund_amount"].sum(),
    refunds["refund_amount"].sum()
)

log_audit(
    "Standalone refund rows",
    len(refunds),
    0,
    "Linked refund amounts to original delivered "
    "orders; preserved separate refund table"
)

# ==================================================
# 11. CREATE TIME FEATURES
# ==================================================

print("\nCREATING ANALYTICAL FEATURES")

delivered["order_date"] = (
    delivered["created_at_ist"].dt.normalize()
)

delivered["hour"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["hour_band"] = np.where(
    delivered["hour"].between(0, 3),
    "Night",
    "Day"
)

delivered["since_launch"] = (
    delivered["created_at_ist"] >= LAUNCH_DATE
)

delivered["week_start"] = (
    delivered["order_date"] -
    pd.to_timedelta(
        delivered["order_date"].dt.day_of_week,
        unit="D"
    )
)

delivered["launch_week"] = (
    (delivered["order_date"] - LAUNCH_DATE)
    .dt.days // 7 + 1
)

delivered["on_time"] = (
    delivered["delivered_minutes"] <=
    delivered["promised_minutes"]
)

# ==================================================
# 12. JOIN EXPERIMENT ASSIGNMENTS
# ==================================================

delivered = delivered.merge(
    experiment[
        ["customer_id", "experiment_group"]
    ],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# ==================================================
# 13. FINAL DATA VALIDATION
# ==================================================

print("\nRUNNING FINAL QUALITY CHECKS")

assert delivered["order_id"].is_unique

assert delivered["status"].eq("DELIVERED").all()

assert not delivered["is_test"].any()

assert delivered["created_at_ist"].notna().all()

assert delivered["delivered_minutes"].notna().all()

assert delivered["delivered_minutes"].ge(0).all()

assert delivered["promised_minutes"].gt(0).all()

assert delivered["experiment_group"].notna().all()

assert delivered["city"].nunique() == 4

assert raw_count == (
    total_duplicates +
    test_count +
    len(cancelled) +
    len(refunds) +
    len(delivered)
), "Transaction row reconciliation failed"

log_audit(
    "Missing delivery duration",
    int(orders["delivered_minutes"].isna().sum()),
    int(delivered["delivered_minutes"].isna().sum()),
    "Missing values belonged to cancelled/refund rows"
)

log_audit(
    "Missing promo codes",
    int(orders["promo_code"].isna().sum()),
    int(delivered["promo_code"].isna().sum()),
    "Preserved optional promotion field"
)

# ==================================================
# 14. EXPORT CLEANED DATA
# ==================================================

print("\nEXPORTING PROCESSED DATA")

delivered.to_parquet(
    PROCESSED / "fact_orders.parquet",
    index=False
)

refunds.to_parquet(
    PROCESSED / "fact_refunds.parquet",
    index=False
)

customers.to_parquet(
    PROCESSED / "dim_customers.parquet",
    index=False
)

stores.to_parquet(
    PROCESSED / "dim_stores.parquet",
    index=False
)

riders.to_parquet(
    PROCESSED / "dim_riders.parquet",
    index=False
)

experiment.to_parquet(
    PROCESSED / "dim_experiment.parquet",
    index=False
)

pd.DataFrame(audit).to_csv(
    REPORTS / "data_quality_audit.csv",
    index=False
)

# ==================================================
# 15. GENERATE RECONCILIATION REPORT
# ==================================================

summary = {
    "raw_rows": raw_count,
    "exact_duplicates_removed": exact_duplicates,
    "logical_duplicates_removed": logical_duplicates,
    "total_duplicates_removed": total_duplicates,
    "raw_utc_rows": raw_utc_count,
    "raw_city_values_corrected": raw_city_changes,
    "test_orders_removed": test_count,
    "cancelled_orders": len(cancelled),
    "refund_rows_reconciled": len(refunds),
    "delivered_orders": len(delivered),
    "unmatched_refunds": unmatched_refunds,
    "total_gmv": round(
        float(delivered["gmv"].sum()), 2
    ),
    "total_refunds": round(
        float(delivered["refund_amount"].sum()), 2
    ),
    "total_net_gmv": round(
        float(delivered["net_gmv"].sum()), 2
    ),
    "first_order_ist": str(
        delivered["created_at_ist"].min()
    ),
    "last_order_ist": str(
        delivered["created_at_ist"].max()
    ),
    "since_launch_orders": int(
        delivered["since_launch"].sum()
    ),
    "since_launch_night_orders": int(
        (
            delivered["since_launch"] &
            delivered["hour_band"].eq("Night")
        ).sum()
    ),
    "refund_exceeds_gmv_orders": int(
        delivered["refund_amount"]
        .gt(delivered["gmv"])
        .sum()
    ),
    "validation_status": "PASSED"
}

with open(
    REPORTS / "cleaning_summary.json",
    "w"
) as file:
    json.dump(summary, file, indent=4)

print("\n" + "=" * 60)
print("FINAL CLEANING SUMMARY")
print("=" * 60)

print(json.dumps(summary, indent=4))

print("\nDATA CLEANING COMPLETED SUCCESSFULLY")
