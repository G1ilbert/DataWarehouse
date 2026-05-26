"""ETL scheduler — reuses etl/pipeline.py.

Runs ETL job:
    * once immediately at startup
    * then every ETL_INTERVAL_HOURS (default 1h)

Errors are caught + logged but do NOT kill the scheduler (next tick retries).
APScheduler chosen over Airflow/Prefect because the ETL is a single
self-contained job — heavier orchestrators are overkill (Inmon 2005:
"the simplest workable solution wins for ETL").
"""
from __future__ import annotations

import logging
import os
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# allow `from etl.pipeline import main` whether running locally or in container
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from etl.pipeline import main as run_pipeline   # noqa: E402

INTERVAL_HOURS = int(os.getenv("ETL_INTERVAL_HOURS", "1"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("bearhouse.scheduler")


def run_etl_job() -> None:
    log.info("=" * 70)
    log.info("ETL job starting ...")
    t0 = time.time()
    try:
        run_pipeline()
        log.info(f"ETL job done in {time.time()-t0:.1f}s")
    except Exception:
        log.exception("ETL job FAILED — will retry next interval")


def main():
    log.info(f"scheduler starting (interval={INTERVAL_HOURS}h)")
    sched = BlockingScheduler(timezone="Asia/Bangkok")
    sched.add_job(run_etl_job, IntervalTrigger(hours=INTERVAL_HOURS),
                  id="etl_hourly", name="Hourly ETL", max_instances=1,
                  coalesce=True)                    # skip backlogged runs
    # run immediately at startup
    sched.add_job(run_etl_job, id="etl_initial", name="Startup ETL")
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("scheduler shutting down")


if __name__ == "__main__":
    main()
