
"""
Zippto Night Owl
Statistical Experiment Analysis

M4: A/B Experiment
B1: Daytime Spillover

Analysis unit: Randomly assigned customer
Method: Intention-to-treat
"""

from pathlib import Path
import duckdb
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]

DB = ROOT / "data" / "warehouse" / "zippto.duckdb"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)

ALPHA = 0.05
RNG = np.random.default_rng(42)

# ==================================================
# 1. CUSTOMER-LEVEL EXPERIMENT DATASET
# ==================================================

users = con.execute("""
    WITH metrics AS (

        SELECT
            customer_id,

            COUNT(*) FILTER (
                WHERE hour_band = 'Night'
            ) AS night_orders,

            COUNT(*) FILTER (
                WHERE hour_band = 'Day'
            ) AS day_orders,

            SUM(gmv) FILTER (
                WHERE hour_band = 'Night'
            ) AS night_gmv,

            SUM(net_revenue) FILTER (
                WHERE hour_band = 'Night'
            ) AS night_revenue,

            SUM(variable_contribution_margin)
                FILTER (
                    WHERE hour_band = 'Night'
                ) AS night_variable_margin,

            SUM(contribution_margin) FILTER (
                WHERE hour_band = 'Night'
            ) AS night_margin,

            SUM(contribution_margin) FILTER (
                WHERE hour_band = 'Day'
            ) AS day_margin

        FROM vw_order_profitability
        WHERE since_launch
        GROUP BY customer_id
    ),

    prelaunch AS (

        SELECT
            customer_id,
            COUNT(*) AS prelaunch_orders,
            SUM(gmv) AS prelaunch_gmv

        FROM fact_orders
        WHERE NOT since_launch
        GROUP BY customer_id
    )

    SELECT
        e.customer_id,
        e.experiment_group,
        c.city,

        COALESCE(m.night_orders, 0)
            AS night_orders,

        COALESCE(m.day_orders, 0)
            AS day_orders,

        COALESCE(m.night_gmv, 0)
            AS night_gmv,

        COALESCE(m.night_revenue, 0)
            AS night_revenue,

        COALESCE(m.night_variable_margin, 0)
            AS night_variable_margin,

        COALESCE(m.night_margin, 0)
            AS night_margin,

        COALESCE(m.day_margin, 0)
            AS day_margin,

        COALESCE(p.prelaunch_orders, 0)
            AS prelaunch_orders,

        COALESCE(p.prelaunch_gmv, 0)
            AS prelaunch_gmv

    FROM dim_experiment e

    JOIN dim_customers c
        ON e.customer_id = c.customer_id

    LEFT JOIN metrics m
        ON e.customer_id = m.customer_id

    LEFT JOIN prelaunch p
        ON e.customer_id = p.customer_id
""").fetchdf()

users["night_conversion"] = (
    users["night_orders"] > 0
).astype(int)

users["night_repeat"] = (
    users["night_orders"] >= 2
).astype(int)

users["total_margin"] = (
    users["night_margin"] + users["day_margin"]
)

assert len(users) == 42000
assert users["customer_id"].is_unique
assert users["night_orders"].sum() == 29343

control = users[
    users["experiment_group"].eq("control")
].copy()

treatment = users[
    users["experiment_group"].eq("free_delivery")
].copy()

print("\nEXPERIMENT DATASET VALIDATED")
print("Control users:", len(control))
print("Treatment users:", len(treatment))

# ==================================================
# 2. RANDOMISATION AND SRM CHECK
# ==================================================

print("\n" + "=" * 70)
print("1. RANDOMISATION CHECKS")
print("=" * 70)

observed = [len(control), len(treatment)]

expected = [len(users) / 2] * 2

srm_stat, srm_p = stats.chisquare(
    observed,
    f_exp=expected
)

print("SRM statistic:", round(srm_stat, 6))
print("SRM p-value:", round(srm_p, 6))

print(
    "SRM status:",
    "No significant mismatch detected"
    if srm_p >= ALPHA
    else "Investigate assignment imbalance"
)

city_table = pd.crosstab(
    users["city"],
    users["experiment_group"]
)

city_chi2, city_p, _, _ = (
    stats.chi2_contingency(city_table)
)

print("\nCity assignment balance:")
print(city_table)

print("City balance p-value:", round(city_p, 6))

# ==================================================
# 3. PRE-LAUNCH BALANCE
# ==================================================

balance_rows = []

for metric in [
    "prelaunch_orders",
    "prelaunch_gmv"
]:

    c = control[metric].to_numpy(dtype=float)
    t = treatment[metric].to_numpy(dtype=float)

    pooled_sd = np.sqrt(
        (c.var(ddof=1) + t.var(ddof=1)) / 2
    )

    smd = (
        (t.mean() - c.mean()) / pooled_sd
        if pooled_sd > 0 else 0
    )

    test = stats.ttest_ind(
        t, c, equal_var=False
    )

    balance_rows.append({
        "metric": metric,
        "control_mean": c.mean(),
        "treatment_mean": t.mean(),
        "standardised_mean_difference": smd,
        "p_value": test.pvalue
    })

balance = pd.DataFrame(balance_rows)

balance.to_csv(
    REPORTS / "experiment_balance.csv",
    index=False
)

print("\nPre-launch balance:")
print(balance.round(6).to_string(index=False))

# ==================================================
# 4. GROUP-LEVEL SUMMARY
# ==================================================

summary_rows = []

for group, df in users.groupby("experiment_group"):

    n = len(df)
    night_orders = df["night_orders"].sum()
    buyers = df["night_conversion"].sum()

    summary_rows.append({
        "experiment_group": group,
        "assigned_users": n,
        "night_buyers": buyers,

        "conversion_pct":
            100 * buyers / n,

        "night_orders": night_orders,

        "night_orders_per_user":
            night_orders / n,

        "orders_per_night_buyer":
            night_orders / buyers,

        "repeat_rate_among_buyers_pct":
            100 * df["night_repeat"].sum() / buyers,

        "night_aov":
            df["night_gmv"].sum() / night_orders,

        "night_variable_margin_per_order":
            df["night_variable_margin"].sum()
            / night_orders,

        "night_margin_per_order":
            df["night_margin"].sum() / night_orders,

        "night_margin_per_user":
            df["night_margin"].sum() / n,

        "day_orders_per_user":
            df["day_orders"].sum() / n,

        "day_margin_per_user":
            df["day_margin"].sum() / n,

        "total_margin_per_user":
            df["total_margin"].sum() / n
    })

summary = pd.DataFrame(summary_rows)

summary.to_csv(
    REPORTS / "experiment_group_summary.csv",
    index=False
)

print("\n" + "=" * 70)
print("2. EXPERIMENT GROUP SUMMARY")
print("=" * 70)

print(summary.round(6).T.to_string())

# ==================================================
# 5. CUSTOMER-LEVEL STATISTICAL TESTS
# ==================================================

def welch_test(metric, c, t):

    c = np.asarray(c, dtype=float)
    t = np.asarray(t, dtype=float)

    nc = len(c)
    nt = len(t)

    cm = c.mean()
    tm = t.mean()

    difference = tm - cm

    vc = c.var(ddof=1) / nc
    vt = t.var(ddof=1) / nt

    se = np.sqrt(vc + vt)

    if se == 0:
        raise ValueError(
            f"Zero standard error: {metric}"
        )

    df = (vc + vt) ** 2 / (
        vc ** 2 / (nc - 1)
        + vt ** 2 / (nt - 1)
    )

    critical = stats.t.ppf(0.975, df)

    result = stats.ttest_ind(
        t, c, equal_var=False
    )

    return {
        "metric": metric,
        "control_mean": cm,
        "treatment_mean": tm,
        "absolute_effect": difference,

        "relative_lift_pct":
            100 * difference / cm
            if cm > 0 else np.nan,

        "ci_lower": difference - critical * se,
        "ci_upper": difference + critical * se,
        "p_value": result.pvalue,

        "significant_95":
            result.pvalue < ALPHA
    }


test_rows = []

metrics = [
    "night_conversion",
    "night_orders",
    "night_repeat",
    "night_gmv",
    "night_variable_margin",
    "night_margin",
    "day_orders",
    "day_margin",
    "total_margin"
]

for metric in metrics:

    test_rows.append(
        welch_test(
            metric,
            control[metric],
            treatment[metric]
        )
    )

tests = pd.DataFrame(test_rows)

# Primary outcome: night orders per assigned user.
# Holm correction across the reported test family.

tests["holm_adjusted_p"] = multipletests(
    tests["p_value"],
    method="holm"
)[1]

tests["significant_after_holm"] = (
    tests["holm_adjusted_p"] < ALPHA
)

tests.to_csv(
    REPORTS / "experiment_statistical_tests.csv",
    index=False
)

print("\n" + "=" * 70)
print("3. STATISTICAL SIGNIFICANCE")
print("=" * 70)

print(tests[[
    "metric",
    "absolute_effect",
    "ci_lower",
    "ci_upper",
    "p_value",
    "holm_adjusted_p",
    "significant_after_holm"
]].round(6).to_string(index=False))

# ==================================================
# 6. CUSTOMER-LEVEL RATIO BOOTSTRAP
# ==================================================

def ratio_bootstrap(
    metric,
    numerator,
    denominator="night_orders",
    iterations=2000
):

    c = control[
        [numerator, denominator]
    ].to_numpy(dtype=float)

    t = treatment[
        [numerator, denominator]
    ].to_numpy(dtype=float)

    control_ratio = (
        c[:, 0].sum() / c[:, 1].sum()
    )

    treatment_ratio = (
        t[:, 0].sum() / t[:, 1].sum()
    )

    effects = []

    for _ in range(iterations):

        cs = c[
            RNG.integers(0, len(c), len(c))
        ]

        ts = t[
            RNG.integers(0, len(t), len(t))
        ]

        if cs[:, 1].sum() == 0:
            continue

        if ts[:, 1].sum() == 0:
            continue

        cr = cs[:, 0].sum() / cs[:, 1].sum()
        tr = ts[:, 0].sum() / ts[:, 1].sum()

        effects.append(tr - cr)

    lower, upper = np.percentile(
        effects, [2.5, 97.5]
    )

    return {
        "metric": metric,
        "control": control_ratio,
        "treatment": treatment_ratio,

        "absolute_effect":
            treatment_ratio - control_ratio,

        "ci_lower": lower,
        "ci_upper": upper,

        "significant_95":
            lower > 0 or upper < 0,

        "bootstrap_iterations": len(effects)
    }


ratio_results = pd.DataFrame([

    ratio_bootstrap(
        "night_aov",
        "night_gmv"
    ),

    ratio_bootstrap(
        "night_variable_margin_per_order",
        "night_variable_margin"
    ),

    ratio_bootstrap(
        "night_margin_per_order",
        "night_margin"
    )
])

ratio_results.to_csv(
    REPORTS / "experiment_ratio_bootstrap.csv",
    index=False
)

print("\n" + "=" * 70)
print("4. AOV AND MARGIN BOOTSTRAP")
print("=" * 70)

print(
    ratio_results.round(6)
    .to_string(index=False)
)

# ==================================================
# 7. WEEKLY NOVELTY EFFECT
# ==================================================

weekly = con.execute("""
    WITH weeks AS (

        SELECT *
        FROM generate_series(1, 8)
            AS w(launch_week)

    ),

    weekly_orders AS (

        SELECT
            customer_id,
            launch_week,
            COUNT(*) AS night_orders

        FROM fact_orders

        WHERE since_launch
          AND hour_band = 'Night'

        GROUP BY customer_id, launch_week
    )

    SELECT
        e.customer_id,
        e.experiment_group,
        w.launch_week,
        COALESCE(o.night_orders, 0)
            AS night_orders

    FROM dim_experiment e

    CROSS JOIN weeks w

    LEFT JOIN weekly_orders o
        ON e.customer_id = o.customer_id
        AND w.launch_week = o.launch_week

    ORDER BY w.launch_week
""").fetchdf()

assert len(weekly) == 42000 * 8

weekly_rows = []

for week, df in weekly.groupby("launch_week"):

    c = df[
        df["experiment_group"].eq("control")
    ]["night_orders"]

    t = df[
        df["experiment_group"].eq("free_delivery")
    ]["night_orders"]

    result = welch_test(
        "weekly_night_orders", c, t
    )

    result["launch_week"] = week

    weekly_rows.append(result)

weekly_results = pd.DataFrame(weekly_rows)

weekly_results["holm_adjusted_p"] = (
    multipletests(
        weekly_results["p_value"],
        method="holm"
    )[1]
)

weekly_results.to_csv(
    REPORTS / "experiment_weekly_effect.csv",
    index=False
)

print("\n" + "=" * 70)
print("5. WEEKLY NOVELTY EFFECT")
print("=" * 70)

print(weekly_results[[
    "launch_week",
    "control_mean",
    "treatment_mean",
    "relative_lift_pct",
    "ci_lower",
    "ci_upper",
    "holm_adjusted_p"
]].round(6).to_string(index=False))

# Compare first two and final two weeks.
# Aggregate by customer to preserve independence.

early = (
    weekly[weekly["launch_week"].le(2)]
    .groupby("customer_id")["night_orders"]
    .sum() / 2
)

late = (
    weekly[weekly["launch_week"].ge(7)]
    .groupby("customer_id")["night_orders"]
    .sum() / 2
)

users["early_weekly_orders"] = (
    users["customer_id"].map(early)
)

users["late_weekly_orders"] = (
    users["customer_id"].map(late)
)

users["novelty_change"] = (
    users["late_weekly_orders"]
    - users["early_weekly_orders"]
)

novelty = welch_test(
    "late_minus_early_treatment_effect",

    users.loc[
        users["experiment_group"].eq("control"),
        "novelty_change"
    ],

    users.loc[
        users["experiment_group"].eq("free_delivery"),
        "novelty_change"
    ]
)

pd.DataFrame([novelty]).to_csv(
    REPORTS / "experiment_novelty_test.csv",
    index=False
)

print("\nEarly vs late treatment effect:")
print(
    pd.DataFrame([novelty])
    .round(6).to_string(index=False)
)

# ==================================================
# 8. BONUS: DAYTIME SPILLOVER
# ==================================================

spillover = tests[
    tests["metric"].isin([
        "day_orders",
        "day_margin",
        "total_margin"
    ])
].copy()

spillover.to_csv(
    REPORTS / "daytime_spillover.csv",
    index=False
)

print("\n" + "=" * 70)
print("6. DAYTIME SPILLOVER")
print("=" * 70)

print(spillover.round(6).to_string(index=False))

# ==================================================
# 9. FINAL VALIDATION
# ==================================================

assert summary["assigned_users"].sum() == 42000

assert summary["night_orders"].sum() == 29343

assert np.isclose(
    users["night_margin"].sum(),
    -631513.43,
    atol=0.10,
    rtol=0
)

assert np.isclose(
    users["day_margin"].sum(),
    14030313.76,
    atol=0.10,
    rtol=0
)

assert weekly["night_orders"].sum() == 29343

assert len(weekly_results) == 8

print("\nEXPERIMENT VALIDATION: PASS")

con.close()

print("\nEXPERIMENT ANALYSIS COMPLETED")
