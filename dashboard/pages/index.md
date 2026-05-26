---
title: Bearhouse — ภาพรวม
---

# 🐻 Bearhouse Analytics

ภาพรวมยอดขายทั้งระบบ — ข้อมูลจาก DuckDB DW (refresh ทุก {parseInt(inputs.etl_interval ?? 1)} ชั่วโมงโดย ETL scheduler)

```sql kpis
SELECT
    COUNT(*)              AS total_orders,
    SUM(total_amount)     AS total_revenue,
    SUM(qty)              AS total_cups,
    AVG(total_amount)     AS avg_line_revenue
FROM bearhouse_dw.fact_sales
```

<Grid cols=4>
    <BigValue data={kpis} value=total_revenue title="Revenue (THB)" fmt=#,##0 />
    <BigValue data={kpis} value=total_orders  title="Orders"        fmt=#,##0 />
    <BigValue data={kpis} value=total_cups    title="Cups Sold"     fmt=#,##0 />
    <BigValue data={kpis} value=avg_line_revenue title="Avg Line (THB)" fmt=#,##0.00 />
</Grid>

## ยอดขายรายเดือน

```sql revenue_by_month
SELECT
    t.year || '-' || LPAD(CAST(t.month AS VARCHAR), 2, '0') AS month_label,
    t.year,
    t.month,
    SUM(f.total_amount)                                     AS revenue,
    SUM(f.qty)                                              AS cups
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_time   t ON t.time_id = f.time_id
GROUP BY t.year, t.month
ORDER BY t.year, t.month
```

<LineChart data={revenue_by_month} x=month_label y=revenue yFmt="฿#,##0" title="Revenue by Month" />

## 5 สาขาที่ขายดีที่สุด

```sql top_branches
SELECT
    b.branch_name,
    b.region,
    SUM(f.total_amount) AS revenue,
    SUM(f.qty)          AS cups
FROM bearhouse_dw.fact_sales f
JOIN bearhouse_dw.dim_branch b ON b.branch_id = f.branch_id
GROUP BY b.branch_name, b.region
ORDER BY revenue DESC
LIMIT 5
```

<BarChart data={top_branches} x=branch_name y=revenue title="Top 5 Branches by Revenue" />

[→ วิเคราะห์ยอดขายต่อ](/sales)  ·  [→ วิเคราะห์สาขา](/branches)
