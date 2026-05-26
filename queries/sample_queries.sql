-- =============================================================================
-- Bearhouse DW — Sample OLAP Queries
-- =============================================================================
-- ตอบคำถาม dashboard ทั้ง 6 ข้อตาม spec
-- รัน: duckdb bearhouse_dw.duckdb < queries/sample_queries.sql
-- =============================================================================

.headers on
.mode column

-- -----------------------------------------------------------------------------
-- Q1) เมนูไหนขายดีที่สุดในแต่ละสาขา
-- -----------------------------------------------------------------------------
WITH menu_sales AS (
    SELECT
        b.branch_name,
        m.menu_name,
        m.size,
        SUM(f.qty)          AS cups_sold,
        SUM(f.total_amount) AS revenue,
        ROW_NUMBER() OVER (
            PARTITION BY f.branch_id
            ORDER BY SUM(f.qty) DESC
        ) AS rank
    FROM fact_sales f
    JOIN dim_branch b ON b.branch_id = f.branch_id
    JOIN dim_menu   m ON m.menu_id   = f.menu_id
    GROUP BY b.branch_name, m.menu_name, m.size, f.branch_id
)
SELECT branch_name, menu_name, size, cups_sold, revenue
FROM menu_sales
WHERE rank = 1
ORDER BY cups_sold DESC;

-- -----------------------------------------------------------------------------
-- Q2) สาขาไหนยอดขายสูงสุดในแต่ละเดือน
-- -----------------------------------------------------------------------------
WITH branch_month AS (
    SELECT
        t.year,
        t.month,
        b.branch_name,
        SUM(f.total_amount) AS revenue,
        ROW_NUMBER() OVER (
            PARTITION BY t.year, t.month
            ORDER BY SUM(f.total_amount) DESC
        ) AS rank
    FROM fact_sales f
    JOIN dim_time   t ON t.time_id   = f.time_id
    JOIN dim_branch b ON b.branch_id = f.branch_id
    GROUP BY t.year, t.month, b.branch_name
)
SELECT year, month, branch_name, revenue
FROM branch_month
WHERE rank = 1
ORDER BY year, month;

-- -----------------------------------------------------------------------------
-- Q3) delivery vs walk-in สัดส่วนเป็นยังไง
-- -----------------------------------------------------------------------------
SELECT
    c.platform,
    c.channel_name,
    SUM(f.qty)          AS cups_sold,
    SUM(f.total_amount) AS revenue,
    ROUND(
        100.0 * SUM(f.total_amount) / SUM(SUM(f.total_amount)) OVER (), 2
    ) AS pct_revenue
FROM fact_sales f
JOIN dim_channel c ON c.channel_id = f.channel_id
GROUP BY c.platform, c.channel_name
ORDER BY revenue DESC;

-- -----------------------------------------------------------------------------
-- Q4) Collaboration promotion ช่วย boost ยอดขายได้กี่ %
-- เทียบ avg_cups/day ของวันที่มี collab active vs วันปกติ
-- -----------------------------------------------------------------------------
WITH daily AS (
    SELECT
        t.date,
        SUM(f.qty)          AS cups,
        SUM(f.total_amount) AS revenue,
        MAX(CASE WHEN p.promo_type = 'collaboration' THEN 1 ELSE 0 END) AS has_collab,
        MAX(CASE WHEN p.promo_type = 'seasonal'      THEN 1 ELSE 0 END) AS has_seasonal
    FROM fact_sales f
    JOIN dim_time      t ON t.time_id      = f.time_id
    JOIN dim_promotion p ON p.promotion_id = f.promotion_id
    GROUP BY t.date
)
SELECT
    CASE
        WHEN has_collab = 1 THEN 'has_collab'
        ELSE 'no_collab'
    END AS day_category,
    COUNT(*)                    AS n_days,
    ROUND(AVG(cups), 0)         AS avg_cups_per_day,
    ROUND(AVG(revenue), 2)      AS avg_revenue_per_day
FROM daily
GROUP BY has_collab
ORDER BY day_category DESC;

-- uplift vs baseline (single row showing the % change)
WITH daily AS (
    SELECT
        t.date,
        SUM(f.qty) AS cups,
        MAX(CASE WHEN p.promo_type = 'collaboration' THEN 1 ELSE 0 END) AS has_collab
    FROM fact_sales f
    JOIN dim_time      t ON t.time_id      = f.time_id
    JOIN dim_promotion p ON p.promotion_id = f.promotion_id
    GROUP BY t.date
),
avg_by AS (
    SELECT has_collab, AVG(cups) AS avg_cups FROM daily GROUP BY has_collab
)
SELECT
    ROUND(100.0 * (collab.avg_cups - no_collab.avg_cups) / no_collab.avg_cups, 2)
        AS collab_uplift_pct_vs_baseline
FROM (SELECT avg_cups FROM avg_by WHERE has_collab = 1) collab
CROSS JOIN (SELECT avg_cups FROM avg_by WHERE has_collab = 0) no_collab;

-- -----------------------------------------------------------------------------
-- Q5) ช่วงเวลาไหน (morning/afternoon/evening) traffic สูงสุด
-- -----------------------------------------------------------------------------
SELECT
    t.hour_slot,
    SUM(f.qty)            AS cups_sold,
    SUM(f.total_amount)   AS revenue,
    ROUND(
        100.0 * SUM(f.qty) / SUM(SUM(f.qty)) OVER (), 2
    ) AS pct_traffic
FROM fact_sales f
JOIN dim_time t ON t.time_id = f.time_id
GROUP BY t.hour_slot
ORDER BY cups_sold DESC;

-- -----------------------------------------------------------------------------
-- Q6) weekday vs weekend
-- -----------------------------------------------------------------------------
WITH daily AS (
    SELECT
        t.date,
        t.day_type,
        SUM(f.qty)          AS cups,
        SUM(f.total_amount) AS revenue
    FROM fact_sales f
    JOIN dim_time t ON t.time_id = f.time_id
    GROUP BY t.date, t.day_type
)
SELECT
    day_type,
    COUNT(*)                AS n_days,
    ROUND(AVG(cups), 0)     AS avg_cups_per_day,
    ROUND(AVG(revenue), 2)  AS avg_revenue_per_day
FROM daily
GROUP BY day_type
ORDER BY day_type;

-- -----------------------------------------------------------------------------
-- Bonus: top 10 best-selling menus overall
-- -----------------------------------------------------------------------------
SELECT
    m.menu_name,
    m.size,
    m.category,
    SUM(f.qty)          AS cups_sold,
    SUM(f.total_amount) AS revenue
FROM fact_sales f
JOIN dim_menu m ON m.menu_id = f.menu_id
GROUP BY m.menu_name, m.size, m.category
ORDER BY cups_sold DESC
LIMIT 10;

-- -----------------------------------------------------------------------------
-- Bonus: regional breakdown
-- -----------------------------------------------------------------------------
SELECT
    b.region,
    COUNT(DISTINCT b.branch_id) AS n_branches,
    SUM(f.qty)                  AS cups_sold,
    SUM(f.total_amount)         AS revenue,
    ROUND(SUM(f.total_amount) / COUNT(DISTINCT b.branch_id), 2) AS revenue_per_branch
FROM fact_sales f
JOIN dim_branch b ON b.branch_id = f.branch_id
GROUP BY b.region
ORDER BY revenue DESC;
