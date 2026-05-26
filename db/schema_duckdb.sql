-- =============================================================================
-- Bearhouse Data Warehouse Schema (DuckDB) — Star Schema
-- =============================================================================
-- ตาม Kimball star schema. ไม่ใช้ FOREIGN KEY — integrity ที่ ETL
-- =============================================================================

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_branch;
DROP TABLE IF EXISTS dim_menu;
DROP TABLE IF EXISTS dim_time;
DROP TABLE IF EXISTS dim_promotion;
DROP TABLE IF EXISTS dim_channel;

-- -----------------------------------------------------------------------------
-- Dimension tables
-- -----------------------------------------------------------------------------
CREATE TABLE dim_branch (
    branch_id       VARCHAR PRIMARY KEY,
    branch_name     VARCHAR,
    location_type   VARCHAR,
    province        VARCHAR,
    region          VARCHAR
);

CREATE TABLE dim_menu (
    menu_id         VARCHAR PRIMARY KEY,
    menu_name       VARCHAR,
    category        VARCHAR,
    has_mochi       BOOLEAN,
    base_price      DECIMAL(8,2),
    size            VARCHAR
);

CREATE TABLE dim_time (
    time_id         VARCHAR PRIMARY KEY,
    date            DATE,
    hour_slot       VARCHAR,        -- 'morning' | 'afternoon' | 'evening'
    day_type        VARCHAR,        -- 'weekday' | 'weekend'
    month           INTEGER,
    year            INTEGER
);

CREATE TABLE dim_promotion (
    promotion_id    VARCHAR PRIMARY KEY,
    promo_name      VARCHAR,
    promo_type      VARCHAR,
    discount_pct    DECIMAL(5,2),
    start_date      DATE,
    end_date        DATE
);

CREATE TABLE dim_channel (
    channel_id      VARCHAR PRIMARY KEY,
    channel_name    VARCHAR,
    platform        VARCHAR
);

-- -----------------------------------------------------------------------------
-- Fact table (transaction grain — 1 row per order line)
-- -----------------------------------------------------------------------------
CREATE TABLE fact_sales (
    order_id        VARCHAR PRIMARY KEY,
    branch_id       VARCHAR,
    menu_id         VARCHAR,
    time_id         VARCHAR,
    promotion_id    VARCHAR,
    channel_id      VARCHAR,
    qty             INTEGER,
    unit_price      DECIMAL(8,2),
    discount_amount DECIMAL(8,2),
    total_amount    DECIMAL(8,2)
);
