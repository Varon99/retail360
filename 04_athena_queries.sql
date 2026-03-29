-- ============================================================
-- Retail360 - Step 4: Analytics Queries (AWS Athena / SQLite)
-- ============================================================
-- Run these in AWS Athena query editor (or locally in SQLite)
-- These answer real business questions a DA would be asked
-- Replace 'retail360.sales' with 'sales' if running in SQLite
-- ============================================================


-- ── 1. OVERALL BUSINESS SNAPSHOT ─────────────────────────────────────────
-- "How is the business performing overall?"

SELECT
    COUNT(DISTINCT order_id)          AS total_orders,
    COUNT(DISTINCT customer_id)       AS unique_customers,
    ROUND(SUM(price), 2)              AS total_revenue,
    ROUND(AVG(price), 2)              AS avg_order_value,
    ROUND(AVG(delivery_days), 1)      AS avg_delivery_days,
    SUM(CASE WHEN is_late THEN 1 ELSE 0 END) AS late_deliveries
FROM retail360.sales;


-- ── 2. MONTHLY REVENUE TREND ─────────────────────────────────────────────
-- "How has revenue trended month over month?"

SELECT
    order_year,
    order_month,
    COUNT(DISTINCT order_id)    AS orders,
    ROUND(SUM(price), 2)        AS revenue,
    ROUND(AVG(price), 2)        AS avg_order_value
FROM retail360.sales
GROUP BY order_year, order_month
ORDER BY order_year, order_month;


-- ── 3. TOP 10 PRODUCT CATEGORIES BY REVENUE ──────────────────────────────
-- "Which categories drive the most revenue?"

SELECT
    category,
    COUNT(DISTINCT order_id)     AS orders,
    ROUND(SUM(price), 2)         AS total_revenue,
    ROUND(AVG(price), 2)         AS avg_price,
    ROUND(SUM(price) * 100.0 /
        SUM(SUM(price)) OVER (), 2) AS revenue_pct
FROM retail360.sales
GROUP BY category
ORDER BY total_revenue DESC
LIMIT 10;


-- ── 4. CUSTOMER STATE ANALYSIS ────────────────────────────────────────────
-- "Which states generate the most revenue and have the most customers?"

SELECT
    customer_state,
    COUNT(DISTINCT customer_id)  AS unique_customers,
    COUNT(DISTINCT order_id)     AS total_orders,
    ROUND(SUM(price), 2)         AS total_revenue,
    ROUND(AVG(delivery_days), 1) AS avg_delivery_days,
    ROUND(SUM(CASE WHEN is_late THEN 1 ELSE 0 END) * 100.0
        / COUNT(*), 1)           AS late_delivery_pct
FROM retail360.sales
GROUP BY customer_state
ORDER BY total_revenue DESC
LIMIT 15;


-- ── 5. DELIVERY PERFORMANCE ANALYSIS ─────────────────────────────────────
-- "How often are we delivering late, and which states are worst?"

SELECT
    customer_state,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN is_late THEN 1 ELSE 0 END) AS late_orders,
    ROUND(
        SUM(CASE WHEN is_late THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1
    ) AS late_pct,
    ROUND(AVG(delivery_days), 1) AS avg_delivery_days
FROM retail360.sales
WHERE delivery_days IS NOT NULL
GROUP BY customer_state
HAVING COUNT(*) > 100
ORDER BY late_pct DESC
LIMIT 10;


-- ── 6. PAYMENT METHOD BREAKDOWN ───────────────────────────────────────────
-- "How do customers prefer to pay?"

SELECT
    payment_type,
    COUNT(DISTINCT order_id)             AS orders,
    ROUND(SUM(payment_value), 2)         AS total_payment_value,
    ROUND(AVG(installments), 1)          AS avg_installments,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_orders
FROM retail360.sales
WHERE payment_type IS NOT NULL
GROUP BY payment_type
ORDER BY orders DESC;


-- ── 7. SELLER PERFORMANCE ────────────────────────────────────────────────
-- "Who are the top sellers and how do they compare on delivery?"

SELECT
    seller_id,
    COUNT(DISTINCT order_id)     AS orders_fulfilled,
    ROUND(SUM(price), 2)         AS total_revenue,
    ROUND(AVG(price), 2)         AS avg_order_value,
    ROUND(AVG(delivery_days), 1) AS avg_delivery_days,
    ROUND(
        SUM(CASE WHEN is_late THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1
    ) AS late_pct
FROM retail360.sales
WHERE seller_id IS NOT NULL
GROUP BY seller_id
HAVING COUNT(DISTINCT order_id) > 20
ORDER BY total_revenue DESC
LIMIT 10;


-- ── 8. REVENUE COHORT BY QUARTER ─────────────────────────────────────────
-- "How does revenue grow quarter over quarter?"

SELECT
    order_year,
    order_quarter,
    CONCAT('Q', CAST(order_quarter AS VARCHAR),
           ' ', CAST(order_year AS VARCHAR))     AS period,
    COUNT(DISTINCT order_id)                     AS orders,
    ROUND(SUM(price), 2)                         AS revenue,
    ROUND(
        (SUM(price) - LAG(SUM(price)) OVER (ORDER BY order_year, order_quarter))
        * 100.0 / NULLIF(LAG(SUM(price)) OVER (ORDER BY order_year, order_quarter), 0),
        1
    ) AS qoq_growth_pct
FROM retail360.sales
GROUP BY order_year, order_quarter
ORDER BY order_year, order_quarter;


-- ── 9. FREIGHT COST VS PRICE ANALYSIS ────────────────────────────────────
-- "Are freight costs eating into product margins by category?"

SELECT
    category,
    ROUND(AVG(price), 2)           AS avg_product_price,
    ROUND(AVG(freight_value), 2)   AS avg_freight_cost,
    ROUND(
        AVG(freight_value) * 100.0 / NULLIF(AVG(price), 0), 1
    ) AS freight_as_pct_of_price
FROM retail360.sales
WHERE price > 0
GROUP BY category
ORDER BY freight_as_pct_of_price DESC
LIMIT 10;


-- ── 10. REPEAT CUSTOMER ANALYSIS ─────────────────────────────────────────
-- "How many customers come back for a second order?"

WITH customer_order_counts AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count
    FROM retail360.sales
    GROUP BY customer_id
)
SELECT
    order_count,
    COUNT(customer_id) AS customers,
    ROUND(COUNT(customer_id) * 100.0 / SUM(COUNT(customer_id)) OVER (), 1) AS pct
FROM customer_order_counts
GROUP BY order_count
ORDER BY order_count;
