"""ETL: OLTP source → DuckDB DW (star schema).

Source = PostgreSQL หรือ DuckDB ตาม config.OLTP_BACKEND.

Steps:
    1. Extract  — pull dimension + transactional tables ลง pandas
    2. Transform —
         - join orders + order_items → fact_sales grain (1 row / line item)
         - derive time_id from order_timestamp
         - validate FK-style integrity (branch/menu มีอยู่จริง)
         - handle missing/unknown promotion → 'PR000' (no_promo)
         - คำนวณ total_amount = (unit_price - discount_amount) * qty
    3. Load    — bulk insert into DuckDB DW

Run:
    python etl/pipeline.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import duckdb
import pandas as pd

import config

DDL_DW = Path(__file__).resolve().parent.parent / "db" / "schema_duckdb.sql"


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------
def _extract_pg() -> dict[str, pd.DataFrame]:
    import psycopg2
    with psycopg2.connect(**config.PG) as conn:
        return {
            "branches":    pd.read_sql("SELECT * FROM branches",    conn),
            "menu_items":  pd.read_sql("SELECT * FROM menu_items",  conn),
            "promotions":  pd.read_sql("SELECT * FROM promotions",  conn),
            "channels":    pd.read_sql("SELECT * FROM channels",    conn),
            "orders":      pd.read_sql("SELECT * FROM orders",      conn),
            "order_items": pd.read_sql("SELECT * FROM order_items", conn),
        }


def _extract_duckdb() -> dict[str, pd.DataFrame]:
    con = duckdb.connect(config.OLTP_DUCKDB_PATH, read_only=True)
    try:
        return {
            "branches":    con.execute("SELECT * FROM branches").fetchdf(),
            "menu_items":  con.execute("SELECT * FROM menu_items").fetchdf(),
            "promotions":  con.execute("SELECT * FROM promotions").fetchdf(),
            "channels":    con.execute("SELECT * FROM channels").fetchdf(),
            "orders":      con.execute("SELECT * FROM orders").fetchdf(),
            "order_items": con.execute("SELECT * FROM order_items").fetchdf(),
        }
    finally:
        con.close()


def extract() -> dict[str, pd.DataFrame]:
    print(f"→ extracting from OLTP ({config.OLTP_BACKEND}) ...")
    t0 = time.time()
    if config.OLTP_BACKEND == "postgres":
        data = _extract_pg()
    elif config.OLTP_BACKEND == "duckdb":
        data = _extract_duckdb()
    else:
        raise ValueError(f"unknown OLTP_BACKEND={config.OLTP_BACKEND!r}")
    for name, df in data.items():
        print(f"   {name:<12s}  {len(df):>10,} rows")
    print(f"   ✓ {time.time()-t0:.1f}s")
    return data


# ---------------------------------------------------------------------------
# Transform
# ---------------------------------------------------------------------------
def derive_time_id(ts: pd.Series) -> pd.DataFrame:
    """
    time_id grain: date + hour_slot (one row per date × slot)
    format: T<YYYYMMDD><M/A/E>
    """
    ts = pd.to_datetime(ts)
    hour = ts.dt.hour
    slot = pd.Series("afternoon", index=ts.index)
    slot[hour < 12] = "morning"
    slot[hour >= 17] = "evening"
    slot_code = slot.map({"morning": "M", "afternoon": "A", "evening": "E"})

    return pd.DataFrame({
        "time_id":   "T" + ts.dt.strftime("%Y%m%d") + slot_code,
        "date":      ts.dt.date,
        "hour_slot": slot,
        "day_type":  ts.dt.weekday.map(lambda w: "weekend" if w >= 5 else "weekday"),
        "month":     ts.dt.month,
        "year":      ts.dt.year,
    })


def transform(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    print("→ transforming ...")
    t0 = time.time()

    branches    = data["branches"]
    menus       = data["menu_items"]
    promotions  = data["promotions"]
    channels    = data["channels"]
    orders      = data["orders"]
    items       = data["order_items"]

    # ----- dimensions: already 1:1 with target schema -----
    dim_branch    = branches
    dim_menu      = menus
    dim_promotion = promotions
    dim_channel   = channels

    # ----- join items ⨝ orders to build fact -----
    fact = items.merge(orders, on="order_id", how="inner", suffixes=("", "_o"))

    # integrity check: drop rows with unknown branch / menu
    n_before = len(fact)
    valid_branch_ids = set(branches["branch_id"])
    valid_menu_ids   = set(menus["menu_id"])
    fact = fact[fact["branch_id"].isin(valid_branch_ids)]
    fact = fact[fact["menu_id"].isin(valid_menu_ids)]
    n_dropped = n_before - len(fact)
    if n_dropped:
        print(f"   ⚠ dropped {n_dropped} fact rows with unknown branch/menu")

    # unknown / missing promo → 'PR000'
    valid_promo_ids = set(promotions["promotion_id"])
    bad_promo = ~fact["promotion_id"].isin(valid_promo_ids) | fact["promotion_id"].isna()
    if bad_promo.any():
        print(f"   ⚠ {bad_promo.sum()} fact rows had unknown/null promo → PR000")
        fact.loc[bad_promo, "promotion_id"] = "PR000"

    # derive time dims
    time_cols = derive_time_id(fact["order_timestamp"])
    fact = pd.concat([fact.reset_index(drop=True), time_cols.reset_index(drop=True)], axis=1)

    dim_time = (
        fact[["time_id", "date", "hour_slot", "day_type", "month", "year"]]
        .drop_duplicates(subset=["time_id"])
        .reset_index(drop=True)
    )

    fact["total_amount"] = (
        (fact["unit_price"] - fact["discount_amount"]) * fact["qty"]
    ).round(2)

    fact_sales = fact[[
        "order_item_id", "branch_id", "menu_id", "time_id",
        "promotion_id", "channel_id", "qty",
        "unit_price", "discount_amount", "total_amount",
    ]].rename(columns={"order_item_id": "order_id"})

    print(f"   dim_branch    {len(dim_branch):>10,}")
    print(f"   dim_menu      {len(dim_menu):>10,}")
    print(f"   dim_time      {len(dim_time):>10,}")
    print(f"   dim_promotion {len(dim_promotion):>10,}")
    print(f"   dim_channel   {len(dim_channel):>10,}")
    print(f"   fact_sales    {len(fact_sales):>10,}")
    print(f"   ✓ {time.time()-t0:.1f}s")

    return {
        "dim_branch":    dim_branch,
        "dim_menu":      dim_menu,
        "dim_time":      dim_time,
        "dim_promotion": dim_promotion,
        "dim_channel":   dim_channel,
        "fact_sales":    fact_sales,
    }


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
def load(tables: dict[str, pd.DataFrame]) -> None:
    print(f"→ loading into DuckDB DW at {config.DUCKDB_PATH}")
    t0 = time.time()
    # fresh DW each run
    p = Path(config.DUCKDB_PATH)
    if p.exists():
        p.unlink()
    wal = p.with_suffix(p.suffix + ".wal")
    if wal.exists():
        wal.unlink()
    con = duckdb.connect(config.DUCKDB_PATH)
    try:
        con.execute(DDL_DW.read_text(encoding="utf-8"))
        for name in ["dim_branch","dim_menu","dim_time","dim_promotion","dim_channel","fact_sales"]:
            df = tables[name]
            con.register("_tmp_df", df)
            con.execute(f"INSERT INTO {name} SELECT * FROM _tmp_df")
            con.unregister("_tmp_df")
            print(f"   {name:<14s} ← {len(df):>10,}")
        con.commit()
    finally:
        con.close()
    print(f"   ✓ {time.time()-t0:.1f}s")


# ---------------------------------------------------------------------------
# Sanity check
# ---------------------------------------------------------------------------
def quick_check() -> None:
    con = duckdb.connect(config.DUCKDB_PATH, read_only=True)
    try:
        total_rev, n_rows = con.execute(
            "SELECT SUM(total_amount), COUNT(*) FROM fact_sales"
        ).fetchone()
        print()
        print(f"📊 fact_sales rows:    {n_rows:>14,}")
        print(f"📊 total revenue:      {total_rev:>14,.2f}  THB")
        if n_rows:
            print(f"📊 avg line revenue:   {total_rev/n_rows:>14,.2f}  THB")
    finally:
        con.close()


def main():
    data = extract()
    tables = transform(data)
    load(tables)
    quick_check()


if __name__ == "__main__":
    main()
