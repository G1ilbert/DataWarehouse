# Bearhouse — Full Stack

ระบบจำลองครบ end-to-end ของร้านชานมไข่มุก **Bearhouse** — POS → OLTP → ETL → DW → Dashboard

```
[POS UI :3000]  ──axios──►  [Backend :8000]  ──asyncpg──►  [PostgreSQL :5432]
                                                                   │
                                                          ┌────────┴────────┐
                                                          ▼                 ▼
                                                  [APScheduler]    (raw OLTP queries)
                                                          │
                                                          ▼  (every 1h)
                                                  [ETL pipeline.py]
                                                          │
                                                          ▼
                                                  [DuckDB DW] ◄──── [Dashboard :3010]
```

## Tech Stack

| Layer | Tool | Why |
|---|---|---|
| POS UI | React 18 + Vite + Tailwind | SPA, fast HMR, small bundle |
| Backend | FastAPI + **SQLModel** + asyncpg | async I/O, single model class for ORM+schema (Ramírez SQLModel docs) |
| OLTP | PostgreSQL 16 | OLTP-grade transactions, concurrent writes |
| ETL | APScheduler + pandas + duckdb | reuses existing `etl/pipeline.py` |
| DW | DuckDB | columnar, file-based, fast OLAP (Raasveldt & Mühleisen, SIGMOD 2019) |
| Dashboard | Evidence.dev | static-site BI, native DuckDB driver |
| Orchestration | Docker Compose | one command up |

### Stack changes vs. the original spec (with rationale)

| Change | Original | Now | Reason |
|---|---|---|---|
| ORM library | SQLAlchemy + Pydantic (separate) | **SQLModel** | -30% boilerplate; written by FastAPI author (Ramírez, sqlmodel.tiangolo.com) |
| PostgreSQL major | 15 | **16** | improved logical replication + perf; backward-compatible (PG Global Dev Group 2023) |
| DW file mounting | bind-mount | **named volume** `dw_data` | avoids Windows host file-locking when scheduler writes + dashboard reads (Docker docs *volumes vs bind mounts*) |
| Master data seeding | implicit | **`seeder` one-shot service** | single source of truth in `data/generate_fake_data.py` (Inmon 2005 §3.4 — master-data governance) |

## โครงสร้าง Project

```
DataWarehouse/
├── docker-compose.yml             ← orchestrates everything
├── .env.example                   ← override knobs
├── config.py                      ← central config (PG / DuckDB / generation)
│
├── backend/                       ← Step 1 — FastAPI POS API
│   ├── main.py, db.py, config.py
│   ├── models/{tables.py, schemas.py}
│   ├── routers/{orders, menu, branches, channels, promotions}.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                      ← Step 2 — React + Vite POS UI
│   ├── src/
│   │   ├── App.jsx, main.jsx, api.js, index.css
│   │   ├── pages/{POS, OrderSummary}.jsx
│   │   └── components/{BranchSelector, MenuGrid, Cart}.jsx
│   ├── package.json, vite.config.js, tailwind.config.js
│   ├── Dockerfile (multi-stage → nginx)
│   └── nginx.conf
│
├── scheduler/                     ← Step 3 — APScheduler around pipeline.py
│   ├── scheduler.py, requirements.txt, Dockerfile
│
├── dashboard/                     ← Step 4 — Evidence.dev
│   ├── pages/{index, sales, branches}.md
│   ├── sources/bearhouse_dw/{connection.yaml, connection.options.yaml}
│   ├── evidence.config.yaml, package.json, Dockerfile
│
├── db/                            (existing) — schema files
│   ├── schema_postgres.sql        (OLTP)
│   ├── schema_oltp_duckdb.sql     (OLTP fallback)
│   └── schema_duckdb.sql          (DW star schema)
│
├── etl/                           (existing) — reused by scheduler
│   └── pipeline.py
│
├── data/                          (existing) — fake data generator
│   └── generate_fake_data.py
│
└── queries/                       (existing) — sample OLAP
    ├── sample_queries.sql
    └── run_demo.py
```

## รัน

> 🚀 **Production deploy** — ดู [DEPLOY.md](./DEPLOY.md) สำหรับ Vercel (frontend) + Railway (backend + Postgres + scheduler) hook กับ GitHub auto-deploy

### Docker Compose (แนะนำสำหรับ local)

```bash
# 1) start Docker Desktop / dockerd ก่อน
docker compose up --build

# 2) เปิดในเบราว์เซอร์
#   POS UI:    http://localhost:3000
#   API docs:  http://localhost:8000/docs
#   Dashboard: http://localhost:3010
```

ลำดับ boot ของ services ถูก gate ด้วย healthcheck + completed-successfully:
```
postgres (healthy) → seeder (one-shot) → backend + scheduler → frontend + dashboard
```

### Local dev (ไม่ใช้ Docker)

```bash
# 1. start a PostgreSQL ที่ไหนสักที่ + create database
$env:PG_PASSWORD = "..."
psql -U postgres -c "CREATE DATABASE bearhouse_oltp"

# 2. apply schema + seed
$env:OLTP_BACKEND = "postgres"
$env:PG_DB = "bearhouse_oltp"
psql -U postgres -d bearhouse_oltp -f db/schema_postgres.sql
python data/generate_fake_data.py            # SCALE_DAYS=30 ก็พอ

# 3. backend
uvicorn backend.main:app --reload

# 4. frontend (terminal ใหม่)
cd frontend
npm install && npm run dev

# 5. scheduler (terminal ใหม่)
python scheduler/scheduler.py

# 6. dashboard (terminal ใหม่)
cd dashboard
npm install && npm run dev
```

## คำถามที่ระบบตอบได้

| # | Question | Answered by |
|---|---|---|
| Q1 | เมนูไหนขายดีที่สุดในแต่ละสาขา | dashboard/sales.md + backend `/api/orders` |
| Q2 | สาขาไหนยอดขายสูงสุดในแต่ละเดือน | dashboard/index.md "Top 5 Branches" |
| Q3 | delivery vs walk-in สัดส่วน | dashboard/sales.md "Channel Mix" |
| Q4 | collab promotion boost กี่ % | dashboard/sales.md "Promo Uplift" |
| Q5 | ช่วงเวลาไหน traffic สูงสุด | dashboard/sales.md "Traffic by Time Slot" |
| Q6 | weekday vs weekend | dashboard/sales.md "Weekday vs Weekend" |

## ข้อกำหนดที่รักษาไว้จาก design เดิม

- ✓ ไม่มี FK constraint ทั้ง OLTP และ DW (integrity ที่ app/ETL layer)
- ✓ Backend POST /api/orders validates branch/channel/menu/promo ก่อน insert
- ✓ ETL pipeline.py validates เหมือนเดิม → drop unknown branch/menu, fallback unknown promo → PR000
- ✓ Microservice — แต่ละ container deploy แยกได้
- ✓ DuckDB สำหรับ DW only, PostgreSQL สำหรับ OLTP

## อ้างอิงทางวิชาการ

| Decision | Academic | Docs |
|---|---|---|
| FastAPI over Flask/Django | — | FastAPI docs |
| Star schema no FK | Kimball (2013) Ch.3 — surrogate keys | DuckDB docs |
| ETL as separate service | Inmon (2005) Ch.7 | APScheduler docs |
| Evidence.dev for BI | Few (2006) *Information Dashboard Design* | evidence.dev docs |
| Docker Compose | Merkel (2014) *Docker: Lightweight Linux Containers* (Linux Journal) | docs.docker.com |
| SQLModel (replace SQLAlchemy+Pydantic) | — | sqlmodel.tiangolo.com (Ramírez) |
| DuckDB for analytics | Raasveldt & Mühleisen (2019) *DuckDB: an Embeddable Analytical RDBMS*, SIGMOD | duckdb.org/docs |
