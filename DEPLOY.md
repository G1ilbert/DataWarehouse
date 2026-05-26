# Deployment Guide

ขั้นตอน hook **GitHub → Vercel (frontend) + Railway (backend + DB + scheduler)**

## Architecture ตอน deploy

```
   GitHub repo  ─────► Vercel  ─────► [Frontend SPA :443]
                                            │ axios
                                            ▼ https
   GitHub repo  ─────► Railway ─────► [Backend API + Postgres + Scheduler]
                                            │
                                            ▼ DuckDB on volume
                                       [Dashboard]   ← local docker compose
                                                       (Vercel ไม่รองรับ DuckDB file)
```

---

## 1. Push repo ขึ้น GitHub ก่อน

```bash
cd D:\Project\DataWarehouse
git init
git add .
git commit -m "init: Bearhouse full stack"

git branch -M main
git remote add origin git@github.com:<your-user>/bearhouse.git
git push -u origin main
```

ตรวจก่อนว่าไม่ติด commit ไฟล์ใหญ่ — `.gitignore` กรอง `*.duckdb` แล้ว ตรวจด้วย:

```bash
git ls-files | findstr /R "\.duckdb$"     # ต้องว่าง
git status --short
```

---

## 2. Railway — Backend + Postgres + Scheduler

### 2.1 สร้าง Project + Postgres

1. ไปที่ [railway.app/new](https://railway.app/new) → **Deploy from GitHub repo** → เลือก repo
2. **Add Plugin → PostgreSQL** ในโปรเจกต์เดียวกัน  
   → Railway สร้าง env var `DATABASE_URL` อัตโนมัติ

### 2.2 Service `backend`

ใน Railway Project → **+ New Service → GitHub Repo** → เลือก repo เดิม

| Setting | Value |
|---|---|
| Root Directory | `/backend` |
| Builder | `Dockerfile` (auto จาก `backend/railway.toml`) |
| Healthcheck path | `/health` (auto จาก `backend/railway.toml`) |

**Variables** (Settings → Variables):

| Key | Value |
|---|---|
| `DATABASE_URL` | คลิก *Add Reference* → เลือก `Postgres.DATABASE_URL` |
| `CORS_ORIGINS` | `["https://<your-frontend>.vercel.app"]` |
| `DB_POOL_SIZE` | `10` (optional) |
| `PORT` | ❌ **ห้ามตั้งเอง** — Railway inject อัตโนมัติ |

backend's `config.py` แปลง `postgresql://` → `postgresql+asyncpg://` ให้เอง ไม่ต้องแก้ URL

Deploy → จะได้ public URL เช่น `https://bearhouse-backend-production.up.railway.app`
**copy URL นี้** สำหรับ Vercel ใช้ต่อ

### 2.3 Service `scheduler` (option A — simplest)

ใน Railway Project → **+ New Service → GitHub Repo** → เลือก repo เดิม

| Setting | Value |
|---|---|
| Root Directory | `/` |
| Custom Build Command | (เว้นว่าง) |
| Dockerfile Path | `scheduler/Dockerfile` |
| Healthcheck path | (เว้นว่าง — scheduler ไม่เปิด HTTP) |

**Variables**:

| Key | Value |
|---|---|
| `OLTP_BACKEND` | `postgres` |
| `PG_HOST` | คลิก *Add Reference* → `Postgres.PGHOST` |
| `PG_PORT` | `5432` |
| `PG_USER` | *Add Reference* → `Postgres.PGUSER` |
| `PG_PASSWORD` | *Add Reference* → `Postgres.PGPASSWORD` |
| `PG_DB` | *Add Reference* → `Postgres.PGDATABASE` |
| `DUCKDB_PATH` | `/data/bearhouse_dw.duckdb` |
| `ETL_INTERVAL_HOURS` | `1` |

**Settings → Volumes** → mount `/data` (Railway managed volume) เพื่อเก็บไฟล์ DW

### 2.4 Service `seeder` (one-shot)

ใน Railway Project → **+ New Service → GitHub Repo** เหมือนเดิม แต่ตั้งเป็น:

| Setting | Value |
|---|---|
| Root Directory | `/` |
| Dockerfile Path | `scheduler/Dockerfile` |
| Custom Start Command | `python data/generate_fake_data.py` |
| Restart Policy | `Never` |

Variables: เหมือน scheduler + `SCALE_DAYS=30` + `OLTP_BACKEND=postgres`

รันหนึ่งครั้งให้ master + demo data เข้าฐานก่อนเปิด backend จริง

---

## 3. Vercel — Frontend

### 3.1 Import GitHub repo

1. ไปที่ [vercel.com/new](https://vercel.com/new) → **Import Git Repository** → เลือก repo
2. **Configure Project**:

| Setting | Value |
|---|---|
| Framework Preset | Vite (auto-detect) |
| Root Directory | `frontend` |
| Build Command | `npm run build` (auto) |
| Output Directory | `dist` (auto) |
| Install Command | `npm install` (auto) |

3. **Environment Variables**:

| Key | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://bearhouse-backend-production.up.railway.app` (จาก Railway 2.2) |

4. Deploy → ได้ public URL เช่น `https://bearhouse.vercel.app`

### 3.2 อัพเดต Railway CORS

ย้อนกลับ Railway Backend service → Variables →
```
CORS_ORIGINS = ["https://bearhouse.vercel.app","https://bearhouse-*.vercel.app"]
```
(`*.vercel.app` รองรับ preview deploy ของ PR)

Trigger redeploy backend → frontend เรียก API ได้

---

## 4. Continuous deploy (auto-hook)

หลัง setup ครบ ทั้ง Vercel และ Railway จะ **listen webhook GitHub อัตโนมัติ**:

| Trigger | Vercel | Railway |
|---|---|---|
| Push → `main` | redeploy production | redeploy ทุก service |
| Open PR | preview URL ใหม่ทุก PR | (PR deploys ต้องเปิด feature) |

ไม่ต้องตั้ง webhook เอง — แค่ connect repo ครั้งแรกพอ

---

## 5. Dashboard (Evidence.dev) — เลือกทาง

DuckDB DW file (232 MB) **ไม่เหมาะ deploy ผ่าน Vercel** เพราะ:
- Vercel build serverless — ไม่มี persistent storage
- Evidence ต้องอ่านไฟล์ ณ build time → ต้อง commit ไฟล์ DW ลง Git (LFS) หรือ source จากที่อื่น

**สามทางเลือก**:

| ทางเลือก | เหมาะกับ | ข้อจำกัด |
|---|---|---|
| (a) รัน local `docker compose up dashboard` | dev / demo | ไม่ได้ deploy ออก public |
| (b) Railway service + shared volume กับ scheduler | production | Railway ยังไม่ share volume ข้าม service ตรงๆ — ต้องใช้ filesystem sync workaround |
| (c) MotherDuck (DuckDB cloud) + Evidence remote source | production | ต้องสมัคร MotherDuck (มี free tier) |

แนะนำ: เริ่มจาก (a) สำหรับ demo report, ค่อยขยับเป็น (c) เมื่อพร้อม production

---

## 6. Verify ทั้ง flow

หลัง deploy ครบ:

```bash
# 1) Frontend ตอบ
curl -I https://bearhouse.vercel.app

# 2) Backend health
curl https://<your-backend>.up.railway.app/health
# → {"status":"ok","version":"0.1.0"}

# 3) Backend ตอบ menu (จะเห็น 20 รายการถ้า seeder รันเรียบร้อย)
curl https://<your-backend>.up.railway.app/api/menu | jq length
# → 20

# 4) ลองสั่ง order
curl -X POST https://<your-backend>.up.railway.app/api/orders \
  -H "Content-Type: application/json" \
  -d '{
    "branch_id":"BR001",
    "channel_id":"CH001",
    "promotion_id":"PR000",
    "items":[{"menu_id":"MNU002","qty":1}]
  }'
```

ถ้าทั้ง 4 ผ่าน — Frontend POS UI ก็จะสั่งออเดอร์ผ่านเว็บได้
