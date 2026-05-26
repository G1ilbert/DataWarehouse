"""Generate fake Bearhouse OLTP data.

Backend chosen via config.OLTP_BACKEND:
    "postgres" → write to PostgreSQL  (real OLTP simulation)
    "duckdb"   → write to bearhouse_oltp.duckdb  (fallback, no server needed)

Run:
    python data/generate_fake_data.py
    SCALE_DAYS=30 python data/generate_fake_data.py        # ทดสอบขนาดเล็ก
    OLTP_BACKEND=postgres python data/generate_fake_data.py
"""
from __future__ import annotations

import random
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

# force UTF-8 on Windows console (default cp1252 chokes on Thai/arrows)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# allow `python data/generate_fake_data.py` from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

import config

random.seed(config.SEED)
np.random.seed(config.SEED)

DDL_PG     = Path(__file__).resolve().parent.parent / "db" / "schema_postgres.sql"
DDL_DUCKDB = Path(__file__).resolve().parent.parent / "db" / "schema_oltp_duckdb.sql"

# ---------------------------------------------------------------------------
# Master data: branches
# ---------------------------------------------------------------------------
# (id, name, location_type, province, region, weight)
BRANCHES = [
    # BKK / metro big malls (high traffic)
    ("BR001", "Siam Square",          "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR002", "Icon Siam",            "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR003", "CentralWorld",         "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR004", "EmQuartier",           "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR005", "Central Ladprao",      "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR006", "Central Rama 9",       "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    ("BR007", "Mega Bangna",          "mall",       "สมุทรปราการ",  "ปริมณฑล",  3.0),
    ("BR008", "Terminal 21 Asok",     "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 3.0),
    # BKK / metro medium malls
    ("BR009", "Fashion Island",       "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR010", "Seacon Bang Khae",     "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR011", "Seacon Square",        "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR012", "Central Westgate",     "mall",       "นนทบุรี",       "ปริมณฑล",  1.5),
    ("BR013", "Central Eastville",    "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR014", "The Mall Bangkapi",    "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR015", "The Mall Ngamwongwan", "mall",       "นนทบุรี",       "ปริมณฑล",  1.5),
    ("BR016", "Central Pinklao",      "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR017", "Future Park Rangsit",  "mall",       "ปทุมธานี",      "ปริมณฑล",  1.5),
    ("BR018", "Central Bangna",       "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR019", "The Mall Bangkae",     "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    ("BR020", "The Mall Thapra",      "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.5),
    # BKK standalone small
    ("BR021", "อารีย์",                "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR022", "สีลม",                 "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR023", "ทองหล่อ",              "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR024", "เอกมัย",                "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR025", "พระราม 3",             "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR026", "รัชดาภิเษก",            "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR027", "ลาดพร้าว 71",          "standalone", "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR028", "Show DC",              "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR029", "Gateway Ekamai",       "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    ("BR030", "Esplanade Ratchada",   "mall",       "กรุงเทพฯ",     "กรุงเทพฯ", 1.0),
    # ต่างจังหวัด (4)
    ("BR031", "Central Chiang Mai",   "mall",       "เชียงใหม่",     "ต่างจังหวัด", 1.5),
    ("BR032", "Baan Juti Hat Yai",    "standalone", "สงขลา",        "ต่างจังหวัด", 1.0),
    ("BR033", "สาขาโคราช",            "standalone", "นครราชสีมา",   "ต่างจังหวัด", 1.0),
    ("BR034", "สาขาเชียงใหม่ 2",       "standalone", "เชียงใหม่",     "ต่างจังหวัด", 1.0),
]
assert len(BRANCHES) == 34

# ---------------------------------------------------------------------------
# Master data: menu items (each size = separate menu_id)
# ---------------------------------------------------------------------------
# (id, name, category, has_mochi, base_price, size, popularity_weight)
MENUS = [
    # ชานม
    ("MNU001", "Bearhouse Milk Tea (Assam)",  "ชานม",     True,  65, "S", 5.0),
    ("MNU002", "Bearhouse Milk Tea (Assam)",  "ชานม",     True,  80, "M", 6.0),
    ("MNU003", "Brown Sugar Milk Tea",        "ชานม",     True,  70, "S", 4.0),
    ("MNU004", "Brown Sugar Milk Tea",        "ชานม",     True,  85, "M", 5.0),
    ("MNU005", "Jasmine Milk Tea",            "ชานม",     False, 65, "S", 3.0),
    ("MNU006", "Jasmine Milk Tea",            "ชานม",     False, 80, "M", 3.5),
    # ช็อกโกแลต
    ("MNU007", "Chocolate Milk Tea",          "ช็อกโกแลต", False, 75, "S", 2.5),
    ("MNU008", "Chocolate Milk Tea",          "ช็อกโกแลต", False, 90, "M", 3.0),
    # ชาผลไม้
    ("MNU009", "Yuzu Black Tea",              "ชาผลไม้",   False, 79, "S", 2.5),
    ("MNU010", "Yuzu Black Tea",              "ชาผลไม้",   False, 89, "M", 3.0),
    ("MNU011", "Lychee Green Tea",            "ชาผลไม้",   False, 79, "S", 2.5),
    ("MNU012", "Lychee Green Tea",            "ชาผลไม้",   False, 89, "M", 3.0),
    ("MNU013", "Peach Tea",                   "ชาผลไม้",   False, 75, "S", 2.0),
    ("MNU014", "Peach Tea",                   "ชาผลไม้",   False, 85, "M", 2.5),
    # โยเกิร์ต / อื่นๆ
    ("MNU015", "Soft Yogurt",                 "โยเกิร์ต",   False, 75, "S", 1.5),
    ("MNU016", "Soft Yogurt",                 "โยเกิร์ต",   False, 89, "M", 2.0),
    ("MNU017", "Genmaicha Latte",             "โยเกิร์ต",   False, 79, "S", 1.5),
    ("MNU018", "Genmaicha Latte",             "โยเกิร์ต",   False, 89, "M", 2.0),
    # ขนม
    ("MNU019", "Mochi Roll (Hokkaido)",       "ขนม",       True,  99, "NA", 1.5),
    ("MNU020", "Milky Chilling Pudding",      "ขนม",       False, 69, "NA", 1.0),
]

# ---------------------------------------------------------------------------
# Master data: promotions
# ---------------------------------------------------------------------------
PROMOTIONS = [
    ("PR000", "no_promo",         "none",          0.0, date(2000,1,1), date(2099,12,31)),
    ("PR001", "le_petit_prince",  "collaboration", 0.0, date(2024,1,1), date(2024,5,31)),
    ("PR002", "new_year_2024",    "seasonal",     10.0, date(2024,1,1), date(2024,1,31)),
    ("PR003", "summer_2024",      "seasonal",      5.0, date(2024,3,1), date(2024,4,30)),
]

# ---------------------------------------------------------------------------
# Master data: channels
# ---------------------------------------------------------------------------
CHANNELS = [
    ("CH001", "walk-in",  "in-store"),
    ("CH002", "GrabFood", "delivery"),
    ("CH003", "LINE MAN", "delivery"),
]

# ===========================================================================
# OLTP backend abstraction
# ===========================================================================
class Backend:
    """Tiny interface: open → create_schema → insert(*) → close."""
    def insert(self, table: str, rows: list[tuple], cols: list[str]) -> None: ...
    def commit(self) -> None: ...
    def close(self) -> None: ...


class PostgresBackend(Backend):
    def __init__(self):
        import psycopg2
        self.conn = psycopg2.connect(**config.PG)
        self.cur = self.conn.cursor()

    def create_schema(self) -> None:
        self.cur.execute(DDL_PG.read_text(encoding="utf-8"))
        self.commit()

    def insert(self, table, rows, cols):
        from psycopg2.extras import execute_values
        if not rows:
            return
        sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES %s"
        execute_values(self.cur, sql, rows, page_size=10000)

    def commit(self): self.conn.commit()
    def close(self):
        self.cur.close()
        self.conn.close()


class DuckDBBackend(Backend):
    def __init__(self):
        import duckdb
        # remove old file so a fresh schema replays cleanly
        p = Path(config.OLTP_DUCKDB_PATH)
        if p.exists():
            p.unlink()
        wal = p.with_suffix(p.suffix + ".wal")
        if wal.exists():
            wal.unlink()
        self.conn = duckdb.connect(config.OLTP_DUCKDB_PATH)

    def create_schema(self) -> None:
        self.conn.execute(DDL_DUCKDB.read_text(encoding="utf-8"))

    def insert(self, table, rows, cols):
        if not rows:
            return
        df = pd.DataFrame(rows, columns=cols)
        self.conn.register("_buf", df)
        self.conn.execute(f"INSERT INTO {table} SELECT {','.join(cols)} FROM _buf")
        self.conn.unregister("_buf")

    def commit(self): self.conn.commit()
    def close(self):  self.conn.close()


def make_backend() -> Backend:
    if config.OLTP_BACKEND == "postgres":
        return PostgresBackend()
    elif config.OLTP_BACKEND == "duckdb":
        return DuckDBBackend()
    raise ValueError(f"unknown OLTP_BACKEND={config.OLTP_BACKEND!r}")


# ===========================================================================
# Generation logic (backend-agnostic)
# ===========================================================================
def insert_master(be: Backend) -> None:
    print("→ inserting master data ...")
    be.insert("branches",
              [(b[0], b[1], b[2], b[3], b[4]) for b in BRANCHES],
              ["branch_id","branch_name","location_type","province","region"])
    be.insert("menu_items",
              [(m[0], m[1], m[2], m[3], m[4], m[5]) for m in MENUS],
              ["menu_id","menu_name","category","has_mochi","base_price","size"])
    be.insert("promotions",
              [tuple(p) for p in PROMOTIONS],
              ["promotion_id","promo_name","promo_type","discount_pct","start_date","end_date"])
    be.insert("channels",
              [tuple(c) for c in CHANNELS],
              ["channel_id","channel_name","platform"])
    be.commit()
    print(f"   ✓ {len(BRANCHES)} branches, {len(MENUS)} menus, "
          f"{len(PROMOTIONS)} promos, {len(CHANNELS)} channels")


def active_promos_for(d: date) -> list[str]:
    return [p[0] for p in PROMOTIONS if p[4] <= d <= p[5]]


def pick_promo(d: date, rng: random.Random) -> str:
    """50% no_promo, ที่เหลือกระจายไป promo ที่ active วันนั้น"""
    active = [p for p in active_promos_for(d) if p != "PR000"]
    if not active or rng.random() < 0.5:
        return "PR000"
    return rng.choice(active)


def cups_today(weight: float, d: date) -> int:
    total_weight = sum(b[5] for b in BRANCHES)
    base = config.BASE_CUPS_PER_DAY * weight / total_weight
    if d.weekday() >= 5:
        base *= config.WEEKEND_BOOST
    if any(p != "PR000" for p in active_promos_for(d)):
        base *= config.PROMO_BOOST
    return int(np.random.poisson(base))


# precompute sampling arrays
MENU_IDS    = np.array([m[0] for m in MENUS])
MENU_PRICES = {m[0]: float(m[4]) for m in MENUS}
MENU_WEIGHTS = np.array([m[6] for m in MENUS])
MENU_PROBS   = MENU_WEIGHTS / MENU_WEIGHTS.sum()

CHANNEL_IDS_ARR = np.array(list(config.CHANNEL_MIX.keys()))
CHANNEL_PROBS   = np.array(list(config.CHANNEL_MIX.values()))

PROMO_DISCOUNT = {p[0]: float(p[3]) for p in PROMOTIONS}


def hour_for_slot(rng: random.Random) -> int:
    bucket = rng.random()
    if bucket < 0.25:
        return rng.randint(9, 11)        # morning
    elif bucket < 0.70:
        return rng.randint(12, 16)       # afternoon (peak)
    return rng.randint(17, 21)           # evening


def generate_day(d: date, day_seq: int) -> tuple[list, list]:
    rng = random.Random(config.SEED + day_seq)
    orders: list = []
    items: list = []
    order_counter = 0
    date_str = d.strftime("%Y%m%d")

    for branch in BRANCHES:
        branch_id, _, _, _, _, weight = branch
        n_cups = cups_today(weight, d)
        if n_cups <= 0:
            continue

        cups_done = 0
        while cups_done < n_cups:
            r = rng.random()
            if r < 0.40:    lines = 1
            elif r < 0.75:  lines = 2
            elif r < 0.90:  lines = 3
            else:           lines = 4
            lines = min(lines, n_cups - cups_done) or 1

            order_counter += 1
            order_id = f"ORD-{date_str}-{order_counter:06d}"
            channel_id  = str(np.random.choice(CHANNEL_IDS_ARR, p=CHANNEL_PROBS))
            promotion_id = pick_promo(d, rng)
            ts = datetime(d.year, d.month, d.day,
                          hour_for_slot(rng), rng.randint(0,59), rng.randint(0,59))
            orders.append((order_id, branch_id, channel_id, promotion_id, ts))

            discount_pct = PROMO_DISCOUNT[promotion_id]
            picked = np.random.choice(MENU_IDS, size=lines, p=MENU_PROBS)
            for ln, mid in enumerate(picked, start=1):
                unit_price = MENU_PRICES[mid]
                qty = 1 if rng.random() < 0.85 else 2
                discount_amount = round(unit_price * discount_pct / 100.0, 2)
                items.append((
                    f"{order_id}-{ln:02d}",
                    order_id,
                    str(mid),
                    int(qty),
                    float(unit_price),
                    float(discount_amount),
                ))
            cups_done += lines

    return orders, items


def flush(be: Backend, orders: list, items: list) -> None:
    be.insert("orders", orders,
              ["order_id","branch_id","channel_id","promotion_id","order_timestamp"])
    be.insert("order_items", items,
              ["order_item_id","order_id","menu_id","qty","unit_price","discount_amount"])
    be.commit()


def main():
    start_date = datetime.strptime(config.START_DATE, "%Y-%m-%d").date()
    days = config.SCALE_DAYS
    print("Bearhouse fake data generator")
    print(f"  range:   {start_date} → {start_date + timedelta(days=days-1)}  ({days} days)")
    print(f"  target:  ~{config.BASE_CUPS_PER_DAY:,} cups/day")
    print(f"  backend: {config.OLTP_BACKEND}", end="")
    if config.OLTP_BACKEND == "duckdb":
        print(f"  ({config.OLTP_DUCKDB_PATH})")
    else:
        print(f"  ({config.PG['host']}:{config.PG['port']}/{config.PG['dbname']})")
    print()

    be = make_backend()
    t0 = time.time()
    try:
        be.create_schema()
        insert_master(be)

        print("→ generating transactional data ...")
        buf_orders: list = []
        buf_items: list = []
        total_orders = total_items = 0

        for i in range(days):
            d = start_date + timedelta(days=i)
            orders, items = generate_day(d, i)
            buf_orders.extend(orders)
            buf_items.extend(items)
            total_orders += len(orders)
            total_items += len(items)

            if len(buf_items) >= config.INSERT_BATCH:
                flush(be, buf_orders, buf_items)
                buf_orders.clear()
                buf_items.clear()

            if (i + 1) % 30 == 0 or i == days - 1:
                elapsed = time.time() - t0
                print(f"   day {i+1:>3}/{days}  "
                      f"orders={total_orders:>9,}  items={total_items:>9,}  "
                      f"elapsed={elapsed:6.1f}s")

        flush(be, buf_orders, buf_items)
    finally:
        be.close()

    print()
    print(f"✓ done in {time.time()-t0:.1f}s")
    print(f"   orders:      {total_orders:,}")
    print(f"   order_items: {total_items:,}")


if __name__ == "__main__":
    main()
