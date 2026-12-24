# Zippto Night Owl
## Business Questions and Answers

All answers use cleaned delivered orders.
Night: 00:00–04:00 IST, end exclusive.
Launch: 28 September 2026.
Currency: INR.

### Q1. Total delivered orders after cleaning

|   delivered_orders |
|-------------------:|
|             316981 |

**SQL query:**

```sql
SELECT COUNT(*) AS delivered_orders
        FROM fact_orders
```

### Q2. Net GMV by city since launch

| city      |     net_gmv |   city_rank |
|:----------|------------:|------------:|
| Bengaluru | 3.21238e+07 |           1 |
| Mumbai    | 2.9164e+07  |           2 |
| Gurugram  | 1.70174e+07 |           3 |
| Hyderabad | 1.68159e+07 |           4 |

**SQL query:**

```sql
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
```

### Q3. Night share of orders since launch

|   total_orders |   night_orders |   night_share_pct |
|---------------:|---------------:|------------------:|
|         173726 |          29343 |             16.89 |

**SQL query:**

```sql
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
```

### Q4. Average order value by hour band

| hour_band   |    aov |
|:------------|-------:|
| Day         | 575.3  |
| Night       | 475.08 |

**SQL query:**

```sql
SELECT
            hour_band,
            ROUND(AVG(gmv), 2) AS aov
        FROM fact_orders
        WHERE since_launch
        GROUP BY hour_band
        ORDER BY hour_band
```

### Q5. On-time delivery percentage

| hour_band   |   delivered_orders |   on_time_orders |   on_time_pct |
|:------------|-------------------:|-----------------:|--------------:|
| Day         |             144383 |            96136 |         66.58 |
| Night       |              29343 |            23566 |         80.31 |

**SQL query:**

```sql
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
```

### Q6. Contribution margin per order by hour band

| hour_band   |   orders |   contribution_margin |   margin_per_order |
|:------------|---------:|----------------------:|-------------------:|
| Day         |   144383 |           1.40303e+07 |              97.17 |
| Night       |    29343 |     -631513           |             -21.52 |

**SQL query:**

```sql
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
```

### Q7. City with worst night margin per order

| city      |   orders |   contribution_margin |   margin_per_order |
|:----------|---------:|----------------------:|-------------------:|
| Hyderabad |     5061 |               -263896 |             -52.14 |

**SQL query:**

```sql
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
```

### Q8. Night customer repeat rate

|   night_customers |   repeat_customers |   repeat_rate_pct |
|------------------:|-------------------:|------------------:|
|              8968 |               7687 |             85.72 |

**SQL query:**

```sql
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
```

### Q9. Refund rate by hour band

| hour_band   |   gross_gmv |     refunded_gmv |   refund_rate_pct |
|:------------|------------:|-----------------:|------------------:|
| Day         | 8.30637e+07 |      1.50378e+06 |              1.81 |
| Night       | 1.39402e+07 | 378998           |              2.72 |

**SQL query:**

```sql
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
```

### Q10. Total duplicate rows removed

|   duplicates_removed |
|---------------------:|
|                 3702 |

**SQL query:**

```sql
SELECT duplicates_removed
        FROM dim_data_quality
```

### Q11. Raw rows with UTC timestamps

|   raw_utc_rows |
|---------------:|
|         102224 |

**SQL query:**

```sql
SELECT raw_utc_rows
        FROM dim_data_quality
```

### Q12. Night orders per assigned user and lift

| experiment_group   |   assigned_users |   total_night_orders |   night_orders_per_user |   lift_vs_control_pct |
|:-------------------|-----------------:|---------------------:|------------------------:|----------------------:|
| control            |            20902 |                13589 |                0.650129 |                  0    |
| free_delivery      |            21098 |                15754 |                0.746706 |                 14.85 |

**SQL query:**

```sql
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
```
