
-- Zippto Night Owl
-- M2: Unit Economics Analysis
-- Grain: City and Hour Band
-- Period: Post-launch

WITH order_metrics AS (

    SELECT
        city,
        hour_band,
        COUNT(*) AS orders,
        SUM(gmv) AS gross_gmv,
        SUM(refund_amount) AS refunds,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost

    FROM vw_order_economics

    WHERE since_launch = TRUE

    GROUP BY city, hour_band

),

store_costs AS (

    SELECT
        city,
        'Night' AS hour_band,
        SUM(fixed_cost) AS store_cost

    FROM fact_store_nights

    GROUP BY city

),

combined AS (

    SELECT
        COALESCE(o.city, s.city) AS city,
        COALESCE(o.hour_band, s.hour_band)
            AS hour_band,

        COALESCE(o.orders, 0) AS orders,
        COALESCE(o.gross_gmv, 0) AS gross_gmv,
        COALESCE(o.refunds, 0) AS refunds,
        COALESCE(o.net_gmv, 0) AS net_gmv,
        COALESCE(o.discounts, 0) AS discounts,
        COALESCE(o.delivery_fees, 0) AS delivery_fees,
        COALESCE(o.net_revenue, 0) AS net_revenue,
        COALESCE(o.rider_cost, 0) AS rider_cost,
        COALESCE(o.packaging_cost, 0) AS packaging_cost,
        COALESCE(s.store_cost, 0) AS store_cost

    FROM order_metrics o

    FULL OUTER JOIN store_costs s
        ON o.city = s.city
        AND o.hour_band = s.hour_band

)

SELECT
    city,
    hour_band,
    orders,

    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refunds, 2) AS refunds,
    ROUND(net_gmv, 2) AS net_gmv,
    ROUND(discounts, 2) AS discounts,
    ROUND(delivery_fees, 2) AS delivery_fees,

    ROUND(
        gross_gmv / NULLIF(orders, 0), 2
    ) AS aov,

    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(rider_cost, 2) AS rider_cost,
    ROUND(packaging_cost, 2) AS packaging_cost,
    ROUND(store_cost, 2) AS store_cost,

    ROUND(
        rider_cost + packaging_cost + store_cost,
        2
    ) AS total_operating_cost,

    ROUND(
        net_revenue
        - rider_cost
        - packaging_cost
        - store_cost,
        2
    ) AS contribution_margin,

    ROUND(
        (
            net_revenue
            - rider_cost
            - packaging_cost
            - store_cost
        ) / NULLIF(orders, 0),
        2
    ) AS margin_per_order,

    ROUND(
        100.0 * refunds
        / NULLIF(gross_gmv, 0),
        2
    ) AS refund_rate_pct

FROM combined

ORDER BY city, hour_band;
