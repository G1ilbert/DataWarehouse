-- =============================================================================
-- Bearhouse OLTP Schema (DuckDB)
-- =============================================================================
-- Mirror ของ schema_postgres.sql แต่ใน DuckDB syntax — ใช้กรณีไม่มี
-- PostgreSQL server พร้อมใช้. ไม่ใช้ FOREIGN KEY ตาม spec — integrity
-- validation ทำที่ ETL layer แทน
-- =============================================================================

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS channels;
DROP TABLE IF EXISTS promotions;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS branches;

CREATE TABLE branches (
    branch_id       VARCHAR PRIMARY KEY,
    branch_name     VARCHAR        NOT NULL,
    location_type   VARCHAR        NOT NULL,
    province        VARCHAR        NOT NULL,
    region          VARCHAR        NOT NULL
);

CREATE TABLE menu_items (
    menu_id         VARCHAR PRIMARY KEY,
    menu_name       VARCHAR        NOT NULL,
    category        VARCHAR        NOT NULL,
    has_mochi       BOOLEAN        NOT NULL DEFAULT FALSE,
    base_price      DECIMAL(8,2)   NOT NULL,
    size            VARCHAR        NOT NULL
);

CREATE TABLE promotions (
    promotion_id    VARCHAR PRIMARY KEY,
    promo_name      VARCHAR        NOT NULL,
    promo_type      VARCHAR        NOT NULL,
    discount_pct    DECIMAL(5,2)   NOT NULL,
    start_date      DATE,
    end_date        DATE
);

CREATE TABLE channels (
    channel_id      VARCHAR PRIMARY KEY,
    channel_name    VARCHAR        NOT NULL,
    platform        VARCHAR        NOT NULL
);

CREATE TABLE orders (
    order_id         VARCHAR PRIMARY KEY,
    branch_id        VARCHAR     NOT NULL,
    channel_id       VARCHAR     NOT NULL,
    promotion_id     VARCHAR     NOT NULL,
    order_timestamp  TIMESTAMP   NOT NULL
);

CREATE TABLE order_items (
    order_item_id    VARCHAR PRIMARY KEY,
    order_id         VARCHAR      NOT NULL,
    menu_id          VARCHAR      NOT NULL,
    qty              INTEGER      NOT NULL,
    unit_price       DECIMAL(8,2) NOT NULL,
    discount_amount  DECIMAL(8,2) NOT NULL DEFAULT 0
);

CREATE INDEX idx_orders_timestamp ON orders (order_timestamp);
CREATE INDEX idx_orders_branch    ON orders (branch_id);
CREATE INDEX idx_orders_channel   ON orders (channel_id);
CREATE INDEX idx_orders_promo     ON orders (promotion_id);
CREATE INDEX idx_items_order      ON order_items (order_id);
CREATE INDEX idx_items_menu       ON order_items (menu_id);
