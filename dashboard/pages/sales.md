---
title: วิเคราะห์ยอดขาย
---

# วิเคราะห์ยอดขาย

## เมนูขายดี Top 10

```sql top_menus
SELECT
    m.menu_name,
    m.size,
    m.category,
    SUM(f.qty)          AS cups,
    SUM(f.total_amount) AS revenue
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_menu   m ON m.menu_id = f.menu_id
GROUP BY m.menu_name, m.size, m.category
ORDER BY cups DESC
LIMIT 10
```

<DataTable data={top_menus} rows=10>
    <Column id=menu_name title="Menu" />
    <Column id=size      title="Size" />
    <Column id=category  title="Category" />
    <Column id=cups      title="Cups Sold" fmt=#,##0 />
    <Column id=revenue   title="Revenue (THB)" fmt=#,##0 />
</DataTable>

## ช่องทางขาย — walk-in vs delivery

```sql channel_mix
SELECT
    c.channel_name,
    c.platform,
    SUM(f.qty)          AS cups,
    SUM(f.total_amount) AS revenue,
    ROUND(100.0 * SUM(f.total_amount) / SUM(SUM(f.total_amount)) OVER (), 2) AS pct
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_channel c ON c.channel_id = f.channel_id
GROUP BY c.channel_name, c.platform
ORDER BY revenue DESC
```

<BarChart data={channel_mix} x=channel_name y=revenue series=platform title="Revenue by Channel" />

## Weekday vs Weekend

```sql weekday_weekend
WITH daily AS (
    SELECT t.date, t.day_type,
           SUM(f.qty) AS cups, SUM(f.total_amount) AS revenue
    FROM bearhouse_dw.fact_sales f
    JOIN bearhouse_dw.dim_time   t ON t.time_id = f.time_id
    GROUP BY t.date, t.day_type
)
SELECT day_type,
       COUNT(*) AS n_days,
       ROUND(AVG(cups), 0)     AS avg_cups_per_day,
       ROUND(AVG(revenue), 2)  AS avg_revenue_per_day
FROM daily
GROUP BY day_type
ORDER BY day_type
```

<DataTable data={weekday_weekend} />

## Promotion uplift — collaboration

```sql collab_uplift
WITH daily AS (
    SELECT t.date, SUM(f.qty) AS cups,
           MAX(CASE WHEN p.promo_type = 'collaboration' THEN 1 ELSE 0 END) AS has_collab
    FROM bearhouse_dw.fact_sales   f
    JOIN bearhouse_dw.dim_time      t ON t.time_id      = f.time_id
    JOIN bearhouse_dw.dim_promotion p ON p.promotion_id = f.promotion_id
    GROUP BY t.date
)
SELECT
    CASE WHEN has_collab = 1 THEN 'มี collab' ELSE 'ไม่มี collab' END AS day_category,
    COUNT(*)                AS n_days,
    ROUND(AVG(cups), 0)     AS avg_cups_per_day
FROM daily
GROUP BY has_collab
ORDER BY day_category
```

<BarChart data={collab_uplift} x=day_category y=avg_cups_per_day title="ผลกระทบ Collaboration Promo" />

## Traffic by Time Slot

```sql time_slot
SELECT
    t.hour_slot,
    SUM(f.qty)          AS cups,
    SUM(f.total_amount) AS revenue
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_time   t ON t.time_id = f.time_id
GROUP BY t.hour_slot
ORDER BY cups DESC
```

<BarChart data={time_slot} x=hour_slot y=cups title="Cups Sold by Time of Day" />
