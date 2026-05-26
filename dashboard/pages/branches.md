---
title: วิเคราะห์สาขา
---

# วิเคราะห์สาขา

## ยอดขายตามภูมิภาค

```sql by_region
SELECT
    b.region,
    COUNT(DISTINCT b.branch_id)                       AS n_branches,
    SUM(f.qty)                                        AS cups,
    SUM(f.total_amount)                               AS revenue,
    ROUND(SUM(f.total_amount) / COUNT(DISTINCT b.branch_id), 2) AS rev_per_branch
FROM bearhouse_dw.fact_sales  f
JOIN bearhouse_dw.dim_branch  b ON b.branch_id = f.branch_id
GROUP BY b.region
ORDER BY revenue DESC
```

<BarChart data={by_region} x=region y=revenue title="Revenue by Region" />

<DataTable data={by_region}>
    <Column id=region          title="ภูมิภาค" />
    <Column id=n_branches      title="สาขา"   fmt=#,##0 />
    <Column id=cups            title="แก้ว"   fmt=#,##0 />
    <Column id=revenue         title="Revenue (THB)" fmt=#,##0 />
    <Column id=rev_per_branch  title="Revenue / สาขา" fmt=#,##0 />
</DataTable>

## Peak Hour ต่อสาขา

```sql peak_hour
WITH per_slot AS (
    SELECT b.branch_name, t.hour_slot,
           SUM(f.qty) AS cups,
           ROW_NUMBER() OVER (PARTITION BY b.branch_id ORDER BY SUM(f.qty) DESC) AS rk
    FROM bearhouse_dw.fact_sales f
    JOIN bearhouse_dw.dim_branch b ON b.branch_id = f.branch_id
    JOIN bearhouse_dw.dim_time   t ON t.time_id   = f.time_id
    GROUP BY b.branch_id, b.branch_name, t.hour_slot
)
SELECT branch_name, hour_slot AS peak_slot, cups
FROM per_slot WHERE rk = 1
ORDER BY cups DESC
LIMIT 15
```

<DataTable data={peak_hour}>
    <Column id=branch_name title="สาขา" />
    <Column id=peak_slot   title="Peak Slot" />
    <Column id=cups        title="Cups in Peak" fmt=#,##0 />
</DataTable>

## สาขาที่ Delivery สัดส่วนสูงสุด

```sql delivery_share
WITH per_branch AS (
    SELECT b.branch_name,
           SUM(CASE WHEN c.platform = 'delivery' THEN f.qty ELSE 0 END) AS delivery_cups,
           SUM(f.qty) AS total_cups
    FROM bearhouse_dw.fact_sales  f
    JOIN bearhouse_dw.dim_branch  b ON b.branch_id  = f.branch_id
    JOIN bearhouse_dw.dim_channel c ON c.channel_id = f.channel_id
    GROUP BY b.branch_name
)
SELECT branch_name,
       total_cups,
       ROUND(100.0 * delivery_cups / total_cups, 2) AS delivery_pct
FROM per_branch
ORDER BY delivery_pct DESC
LIMIT 10
```

<BarChart data={delivery_share} x=branch_name y=delivery_pct title="Delivery Share by Branch (Top 10)" />

## ทุกสาขา — Revenue Table

```sql all_branches
SELECT
    b.branch_name,
    b.region,
    b.location_type,
    SUM(f.qty)          AS cups,
    SUM(f.total_amount) AS revenue
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_branch b ON b.branch_id = f.branch_id
GROUP BY b.branch_name, b.region, b.location_type
ORDER BY revenue DESC
```

<DataTable data={all_branches} rows=20 search=true>
    <Column id=branch_name   title="สาขา" />
    <Column id=region        title="ภูมิภาค" />
    <Column id=location_type title="Type" />
    <Column id=cups          title="แก้ว"          fmt=#,##0 />
    <Column id=revenue       title="Revenue (THB)" fmt=#,##0 />
</DataTable>
