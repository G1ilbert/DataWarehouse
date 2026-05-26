-- =============================================================================
-- Bearhouse OLTP Schema (PostgreSQL)
-- =============================================================================
-- Normalized OLTP-style schema. ไม่ใช้ FOREIGN KEY ตาม spec
-- integrity validation ทำที่ ETL layer แทน
-- =============================================================================

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS channels;
DROP TABLE IF EXISTS promotions;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS branches;

-- -----------------------------------------------------------------------------
-- Reference tables
-- -----------------------------------------------------------------------------
CREATE TABLE branches (
    branch_id       VARCHAR(16) PRIMARY KEY,
    branch_name     VARCHAR(100)   NOT NULL,
    location_type   VARCHAR(20)    NOT NULL,   -- 'mall' | 'standalone'
    province        VARCHAR(50)    NOT NULL,
    region          VARCHAR(30)    NOT NULL    -- 'กรุงเทพฯ' | 'ปริมณฑล' | 'ต่างจังหวัด'
);

CREATE TABLE menu_items (
    menu_id         VARCHAR(16) PRIMARY KEY,
    menu_name       VARCHAR(100)  NOT NULL,
    category        VARCHAR(30)   NOT NULL,    -- 'ชานม' | 'ชาผลไม้' | 'ช็อกโกแลต' | 'โยเกิร์ต' | 'ขนม'
    has_mochi       BOOLEAN       NOT NULL DEFAULT FALSE,
    base_price      DECIMAL(8,2)  NOT NULL,
    size            VARCHAR(4)    NOT NULL     -- 'S' | 'M' | 'NA' (ขนม)
);

CREATE TABLE promotions (
    promotion_id    VARCHAR(16) PRIMARY KEY,
    promo_name      VARCHAR(100)  NOT NULL,
    promo_type      VARCHAR(20)   NOT NULL,    -- 'collaboration' | 'seasonal' | 'none'
    discount_pct    DECIMAL(5,2)  NOT NULL,
    start_date      DATE,
    end_date        DATE
);

CREATE TABLE channels (
    channel_id      VARCHAR(16) PRIMARY KEY,
    channel_name    VARCHAR(50)   NOT NULL,    -- 'walk-in' | 'GrabFood' | 'LINE MAN'
    platform        VARCHAR(20)   NOT NULL     -- 'in-store' | 'delivery'
);

-- -----------------------------------------------------------------------------
-- Transactional tables
-- -----------------------------------------------------------------------------
CREATE TABLE orders (
    order_id         VARCHAR(32) PRIMARY KEY,
    branch_id        VARCHAR(16) NOT NULL,
    channel_id       VARCHAR(16) NOT NULL,
    promotion_id     VARCHAR(16) NOT NULL,
    order_timestamp  TIMESTAMP   NOT NULL
);

CREATE TABLE order_items (
    order_item_id    VARCHAR(40) PRIMARY KEY,
    order_id         VARCHAR(32) NOT NULL,
    menu_id          VARCHAR(16) NOT NULL,
    qty              INTEGER     NOT NULL,
    unit_price       DECIMAL(8,2) NOT NULL,
    discount_amount  DECIMAL(8,2) NOT NULL DEFAULT 0
);

-- -----------------------------------------------------------------------------
-- Indexes (no FKs — but indexes help ETL scans and analytics queries)
-- -----------------------------------------------------------------------------
CREATE INDEX idx_orders_timestamp ON orders (order_timestamp);
CREATE INDEX idx_orders_branch    ON orders (branch_id);
CREATE INDEX idx_orders_channel   ON orders (channel_id);
CREATE INDEX idx_orders_promo     ON orders (promotion_id);
CREATE INDEX idx_items_order      ON order_items (order_id);
CREATE INDEX idx_items_menu       ON order_items (menu_id);
