"""Convenience runner: รัน sample_queries.sql ทั้งหมดผ่าน DuckDB
แล้ว pretty-print ผลแต่ละ block. รัน:
    python queries/run_demo.py
"""
from __future__ import annotations
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import duckdb
import config

QUERIES = [
    ("Q1) best-selling menu per branch (top 10 branches by cups)", """
WITH menu_sales AS (
    SELECT b.branch_name, m.menu_name, m.size,
           SUM(f.qty) cups, SUM(f.total_amount) revenue,
           ROW_NUMBER() OVER (PARTITION BY f.branch_id ORDER BY SUM(f.qty) DESC) rk
    FROM fact_sales f
    JOIN dim_branch b ON b.branch_id=f.branch_id
    JOIN dim_menu   m ON m.menu_id  =f.menu_id
    GROUP BY b.branch_name, m.menu_name, m.size, f.branch_id
)
SELECT branch_name, menu_name, size, cups, revenue
FROM menu_sales WHERE rk=1 ORDER BY cups DESC LIMIT 10
"""),
    ("Q2) top branch each month", """
WITH branch_month AS (
    SELECT t.year, t.month, b.branch_name, SUM(f.total_amount) revenue,
           ROW_NUMBER() OVER (PARTITION BY t.year, t.month ORDER BY SUM(f.total_amount) DESC) rk
    FROM fact_sales f
    JOIN dim_time   t ON t.time_id  =f.time_id
    JOIN dim_branch b ON b.branch_id=f.branch_id
    GROUP BY t.year, t.month, b.branch_name
)
SELECT year, month, branch_name, revenue
FROM branch_month WHERE rk=1 ORDER BY year, month
"""),
    ("Q3) delivery vs walk-in share", """
SELECT c.platform, c.channel_name,
       SUM(f.qty) cups, SUM(f.total_amount) revenue,
       ROUND(100.0 * SUM(f.total_amount) / SUM(SUM(f.total_amount)) OVER (), 2) pct_revenue
FROM fact_sales f JOIN dim_channel c ON c.channel_id=f.channel_id
GROUP BY c.platform, c.channel_name ORDER BY revenue DESC
"""),
    ("Q4a) days with collab active vs no collab — avg cups/day", """
WITH daily AS (
    SELECT t.date, SUM(f.qty) cups, SUM(f.total_amount) revenue,
           MAX(CASE WHEN p.promo_type='collaboration' THEN 1 ELSE 0 END) has_collab
    FROM fact_sales f
    JOIN dim_time      t ON t.time_id     =f.time_id
    JOIN dim_promotion p ON p.promotion_id=f.promotion_id
    GROUP BY t.date
)
SELECT CASE WHEN has_collab=1 THEN 'has_collab' ELSE 'no_collab' END day_category,
       COUNT(*) n_days,
       ROUND(AVG(cups), 0) avg_cups_per_day,
       ROUND(AVG(revenue), 2) avg_revenue_per_day
FROM daily GROUP BY has_collab ORDER BY day_category DESC
"""),
    ("Q4b) collab uplift % (single number)", """
WITH daily AS (
    SELECT t.date, SUM(f.qty) cups,
           MAX(CASE WHEN p.promo_type='collaboration' THEN 1 ELSE 0 END) has_collab
    FROM fact_sales f
    JOIN dim_time      t ON t.time_id     =f.time_id
    JOIN dim_promotion p ON p.promotion_id=f.promotion_id
    GROUP BY t.date
),
avg_by AS (SELECT has_collab, AVG(cups) avg_cups FROM daily GROUP BY has_collab)
SELECT ROUND(100.0*(c.avg_cups - nc.avg_cups)/nc.avg_cups, 2) AS collab_uplift_pct
FROM (SELECT avg_cups FROM avg_by WHERE has_collab=1) c
CROSS JOIN (SELECT avg_cups FROM avg_by WHERE has_collab=0) nc
"""),
    ("Q5) traffic by time slot", """
SELECT t.hour_slot, SUM(f.qty) cups, SUM(f.total_amount) revenue,
       ROUND(100.0 * SUM(f.qty) / SUM(SUM(f.qty)) OVER (), 2) pct_traffic
FROM fact_sales f JOIN dim_time t ON t.time_id=f.time_id
GROUP BY t.hour_slot ORDER BY cups DESC
"""),
    ("Q6) weekday vs weekend", """
WITH daily AS (
    SELECT t.date, t.day_type, SUM(f.qty) cups, SUM(f.total_amount) revenue
    FROM fact_sales f JOIN dim_time t ON t.time_id=f.time_id
    GROUP BY t.date, t.day_type
)
SELECT day_type, COUNT(*) n_days,
       ROUND(AVG(cups), 0) avg_cups_per_day,
       ROUND(AVG(revenue), 2) avg_revenue_per_day
FROM daily GROUP BY day_type ORDER BY day_type
"""),
    ("Bonus: regional breakdown", """
SELECT b.region, COUNT(DISTINCT b.branch_id) n_branches,
       SUM(f.qty) cups, SUM(f.total_amount) revenue,
       ROUND(SUM(f.total_amount)/COUNT(DISTINCT b.branch_id), 2) rev_per_branch
FROM fact_sales f JOIN dim_branch b ON b.branch_id=f.branch_id
GROUP BY b.region ORDER BY revenue DESC
"""),
    ("Bonus: top 10 menus overall", """
SELECT m.menu_name, m.size, m.category, SUM(f.qty) cups, SUM(f.total_amount) revenue
FROM fact_sales f JOIN dim_menu m ON m.menu_id=f.menu_id
GROUP BY m.menu_name, m.size, m.category
ORDER BY cups DESC LIMIT 10
"""),
]


def main():
    con = duckdb.connect(config.DUCKDB_PATH, read_only=True)
    try:
        for title, sql in QUERIES:
            print()
            print("=" * 90)
            print(title)
            print("=" * 90)
            df = con.execute(sql).fetchdf()
            print(df.to_string(index=False))
    finally:
        con.close()


if __name__ == "__main__":
    main()
