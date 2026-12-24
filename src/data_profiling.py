
from pathlib import Path
import pandas as pd
import json

# Project paths
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

summary = []
column_profiles = []

# Profile all CSV files
for file in sorted(RAW_DIR.glob("*.csv")):

    df = pd.read_csv(file, low_memory=False)

    print("\n" + "=" * 70)
    print(f"DATASET: {file.name}")
    print("=" * 70)

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Exact duplicate rows: {df.duplicated().sum():,}")
    print(f"Missing values: {df.isna().sum().sum():,}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values by column:")
    print(df.isna().sum())

    print("\nSample records:")
    print(df.head(3).to_string(index=False))

    summary.append({
        "dataset": file.name,
        "rows": len(df),
        "columns": len(df.columns),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "missing_values": int(df.isna().sum().sum())
    })

    for column in df.columns:
        column_profiles.append({
            "dataset": file.name,
            "column": column,
            "data_type": str(df[column].dtype),
            "missing_count": int(df[column].isna().sum()),
            "missing_pct": round(df[column].isna().mean() * 100, 2),
            "unique_values": int(df[column].nunique())
        })

# Save profiling reports
pd.DataFrame(summary).to_csv(
    REPORT_DIR / "raw_data_summary.csv", index=False
)

pd.DataFrame(column_profiles).to_csv(
    REPORT_DIR / "column_profile.csv", index=False
)

# Inspect cost parameters
with open(RAW_DIR / "cost_sheet.json") as file:
    costs = json.load(file)

print("\nCOST PARAMETERS")
print(json.dumps(costs, indent=2))

print("\nData profiling completed successfully.")
print("Reports saved in the reports folder.")
