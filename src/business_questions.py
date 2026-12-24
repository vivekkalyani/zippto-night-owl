
"""
Zippto Night Owl
Business Questions and SQL Answer Table
Requirement: M3 - 12 Business Questions
"""

from pathlib import Path
import duckdb
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[1]

DB = ROOT / "data" / "warehouse" / "zippto.duckdb"
REPORTS = ROOT / "reports"
SQL = ROOT / "sql"

REPORTS.mkdir(parents=True, exist_ok=True)
SQL.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB))

# Load verified data quality metrics

with open(REPORTS / "cleaning_summary.json") as file:
    cleaning_summary = json.load(file)

quality_metrics = pd.DataFrame([{
    "duplicates_removed":
        cleaning_summary["total_duplicates_removed"],
    "raw_utc_rows":
        cleaning_summary["raw_utc_rows"]
}])

con.register("quality_metrics_df", quality_metrics)

con.execute("""
    CREATE OR REPLACE TABLE dim_data_quality AS
    SELECT * FROM quality_metrics_df
""")

con.unregister("quality_metrics_df")

questions = {

    # Q1
    1: (
        "Total delivered orders after cleaning",
        """
        SELECT COUNT(*) AS delivered_orders
        FROM fact_orders
        """
    ),

    # Q2
    2: (
        "Net GMV by city since launch",
        """
        SELECT
            city,
            ROUND(SUM(net_gmv), 2) AS net_gmv,
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank
        FROM fact_orders
        WHERE since_launch
        GROUP BY city
        ORDER BY city_rank
        """
    ),

    # Q3
    3: (
        "Night share of orders since launch",
        """
        SELECT
            COUNT(*) AS total_orders,
            COUNT(*) FILTER (
                WHERE hour_band = 'Night'
            ) AS night_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE hour_band = 'Night'
                ) / COUNT(*),
                2
            ) AS night_share_pct
        FROM fact_orders
        WHERE since_launch
        """
    ),

    # Q4
    4: (
        "Average order value by hour band",
        """
        SELECT
            hour_band,
            ROUND(AVG(gmv), 2) AS aov
        FROM fact_orders
        WHERE since_launch
        GROUP BY hour_band
        ORDER BY hour_band
        """
    ),

    # Q5
    5: (
        "On-time delivery percentage",
        """
        SELECT
            hour_band,
            COUNT(*) AS delivered_orders,
            COUNT(*) FILTER (
                WHERE delivered_minutes
                    <= promised_minutes
            ) AS on_time_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE delivered_minutes
                        <= promised_minutes
                ) / COUNT(*),
                2
            ) AS on_time_pct
        FROM fact_orders
        WHERE since_launch
        GROUP BY hour_band
        ORDER BY hour_band
        """
    ),

    # Q6
    6: (
        "Contribution margin per order by hour band",
        """
        WITH economics AS (
            SELECT
                hour_band,
                COUNT(*) AS orders,
                SUM(net_revenue) AS revenue,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging
            FROM vw_order_economics
            WHERE since_launch
            GROUP BY hour_band
        ),

        fixed_cost AS (
            SELECT
                SUM(fixed_cost) AS store_cost
            FROM fact_store_nights
        )

        SELECT
            e.hour_band,
            e.orders,
            ROUND(
                e.revenue
                - e.rider_cost
                - e.packaging
                - CASE
                    WHEN e.hour_band = 'Night'
                    THEN f.store_cost
                    ELSE 0
                  END,
                2
            ) AS contribution_margin,

            ROUND(
                (
                    e.revenue
                    - e.rider_cost
                    - e.packaging
                    - CASE
                        WHEN e.hour_band = 'Night'
                        THEN f.store_cost
                        ELSE 0
                      END
                ) / NULLIF(e.orders, 0),
                2
            ) AS margin_per_order

        FROM economics e
        CROSS JOIN fixed_cost f
        ORDER BY e.hour_band
        """
    ),

    # Q7
    7: (
        "City with worst night margin per order",
        """
        WITH order_margin AS (
            SELECT
                city,
                COUNT(*) AS orders,
                SUM(variable_contribution_margin)
                    AS variable_margin
            FROM vw_order_economics
            WHERE since_launch
              AND hour_band = 'Night'
            GROUP BY city
        ),

        fixed_cost AS (
            SELECT
                city,
                SUM(fixed_cost) AS store_cost
            FROM fact_store_nights
            GROUP BY city
        )

        SELECT
            f.city,
            COALESCE(o.orders, 0) AS orders,
            ROUND(
                COALESCE(o.variable_margin, 0)
                - f.store_cost,
                2
            ) AS contribution_margin,

            ROUND(
                (
                    COALESCE(o.variable_margin, 0)
                    - f.store_cost
                ) / NULLIF(o.orders, 0),
                2
            ) AS margin_per_order

        FROM fixed_cost f
        LEFT JOIN order_margin o
            ON f.city = o.city

        WHERE o.orders > 0

        ORDER BY margin_per_order ASC
        LIMIT 1
        """
    ),

    # Q8
    8: (
        "Night customer repeat rate",
        """
        WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM fact_orders
            WHERE since_launch
              AND hour_band = 'Night'
            GROUP BY customer_id
        )

        SELECT
            COUNT(*) AS night_customers,
            COUNT(*) FILTER (
                WHERE night_orders >= 2
            ) AS repeat_customers,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE night_orders >= 2
                ) / COUNT(*),
                2
            ) AS repeat_rate_pct
        FROM customer_orders
        """
    ),

    # Q9
    9: (
        "Refund rate by hour band",
        """
        SELECT
            hour_band,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(refund_amount), 2)
                AS refunded_gmv,
            ROUND(
                100.0 * SUM(refund_amount)
                / NULLIF(SUM(gmv), 0),
                2
            ) AS refund_rate_pct
        FROM fact_orders
        WHERE since_launch
        GROUP BY hour_band
        ORDER BY hour_band
        """
    ),

    # Q10
    10: (
        "Total duplicate rows removed",
        """
        SELECT duplicates_removed
        FROM dim_data_quality
        """
    ),

    # Q11
    11: (
        "Raw rows with UTC timestamps",
        """
        SELECT raw_utc_rows
        FROM dim_data_quality
        """
    ),

    # Q12
    12: (
        "Night orders per assigned user and lift",
        """
        WITH customer_night_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM fact_orders
            WHERE since_launch
              AND hour_band = 'Night'
            GROUP BY customer_id
        ),

        group_metrics AS (
            SELECT
                e.experiment_group,
                COUNT(*) AS assigned_users,
                SUM(COALESCE(n.night_orders, 0))
                    AS total_night_orders,
                AVG(COALESCE(n.night_orders, 0))
                    AS orders_per_user

            FROM dim_experiment e

            LEFT JOIN customer_night_orders n
                ON e.customer_id = n.customer_id

            GROUP BY e.experiment_group
        ),

        control AS (
            SELECT orders_per_user AS baseline
            FROM group_metrics
            WHERE experiment_group = 'control'
        )

        SELECT
            g.experiment_group,
            g.assigned_users,
            g.total_night_orders,
            ROUND(g.orders_per_user, 6)
                AS night_orders_per_user,

            ROUND(
                100.0 * (
                    g.orders_per_user
                    / NULLIF(c.baseline, 0) - 1
                ),
                2
            ) AS lift_vs_control_pct

        FROM group_metrics g
        CROSS JOIN control c

        ORDER BY g.experiment_group
        """
    )
}

# Execute every question and collect results

answer_rows = []
sql_sections = []
results = {}

markdown = [
    "# Zippto Night Owl",
    "## Business Questions and Answers",
    "",
    "All answers use cleaned delivered orders.",
    "Night: 00:00–04:00 IST, end exclusive.",
    "Launch: 28 September 2026.",
    "Currency: INR.",
    ""
]

for number, (question, query) in questions.items():

    query = query.strip()

    result = con.execute(query).fetchdf()

    results[number] = result

    print("\n" + "=" * 70)
    print(f"Q{number}. {question}")
    print("=" * 70)

    print(result.to_string(index=False))

    answer_rows.append({
        "question_id": f"Q{number}",
        "question": question,
        "answer": result.to_json(
            orient="records"
        ),
        "sql_query": query
    })

    sql_sections.append(
        f"-- Q{number}. {question}\n"
        f"{query};\n"
    )

    markdown.extend([
        f"### Q{number}. {question}",
        "",
        result.to_markdown(index=False),
        "",
        "**SQL query:**",
        "",
        "```sql",
        query,
        "```",
        ""
    ])

# Validate key answers

assert results[1].iloc[0]["delivered_orders"] == 316981

assert results[3].iloc[0]["night_orders"] == 29343

assert results[10].iloc[0]["duplicates_removed"] == 3702

assert results[11].iloc[0]["raw_utc_rows"] == 102224

assert results[12]["assigned_users"].sum() == 42000

assert results[12]["total_night_orders"].sum() == 29343

assert len(answer_rows) == 12

# Export answer table

pd.DataFrame(answer_rows).to_csv(
    REPORTS / "business_answers.csv",
    index=False
)

# Export human-readable report

(REPORTS / "business_answers.md").write_text(
    "\n".join(markdown),
    encoding="utf-8"
)

# Export standalone SQL queries

(SQL / "02_business_questions.sql").write_text(
    "\n\n".join(sql_sections),
    encoding="utf-8"
)

con.close()

print("\n" + "=" * 70)
print("ALL 12 BUSINESS QUESTIONS COMPLETED")
print("=" * 70)

print("Answer validation: PASS")
print("CSV answer table generated")
print("Markdown answer report generated")
print("Reproducible SQL queries generated")
