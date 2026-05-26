"""Central config — connection strings + generation knobs.

Override any value via environment variable. ตัวอย่าง:
    SCALE_DAYS=30 python data/generate_fake_data.py
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# PostgreSQL (OLTP source)
# ---------------------------------------------------------------------------
PG = {
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", "5432")),
    "dbname": os.getenv("PG_DB", "bearhouse"),
    "user": os.getenv("PG_USER", "postgres"),
    "password": os.getenv("PG_PASSWORD", "postgres"),
}

# ---------------------------------------------------------------------------
# OLTP source: "postgres" (real PG) หรือ "duckdb" (fallback ไม่ต้องมี PG server)
# ---------------------------------------------------------------------------
OLTP_BACKEND = os.getenv("OLTP_BACKEND", "duckdb")   # "postgres" | "duckdb"
OLTP_DUCKDB_PATH = os.getenv("OLTP_DUCKDB_PATH", str(ROOT / "bearhouse_oltp.duckdb"))

# ---------------------------------------------------------------------------
# DuckDB (Data Warehouse target)
# ---------------------------------------------------------------------------
DUCKDB_PATH = os.getenv("DUCKDB_PATH", str(ROOT / "bearhouse_dw.duckdb"))

# ---------------------------------------------------------------------------
# Data generation knobs
# ---------------------------------------------------------------------------
START_DATE = os.getenv("START_DATE", "2024-01-01")
SCALE_DAYS = int(os.getenv("SCALE_DAYS", "365"))          # ทั้งปี
BASE_CUPS_PER_DAY = int(os.getenv("BASE_CUPS_PER_DAY", "8000"))
WEEKEND_BOOST = float(os.getenv("WEEKEND_BOOST", "1.30"))  # +30%
PROMO_BOOST = float(os.getenv("PROMO_BOOST", "1.15"))      # +15%
SEED = int(os.getenv("SEED", "42"))

# Channel mix (must sum to 1.0)
CHANNEL_MIX = {
    "CH001": 0.60,   # walk-in
    "CH002": 0.25,   # GrabFood
    "CH003": 0.15,   # LINE MAN
}

# Batch size for bulk inserts
INSERT_BATCH = int(os.getenv("INSERT_BATCH", "50000"))
