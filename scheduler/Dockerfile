FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    TZ=Asia/Bangkok

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev tzdata \
 && rm -rf /var/lib/apt/lists/*

COPY scheduler/requirements.txt /app/scheduler/requirements.txt
RUN pip install --no-cache-dir -r /app/scheduler/requirements.txt

# copy ETL + DB schemas + central config that pipeline imports
COPY scheduler /app/scheduler
COPY etl /app/etl
COPY db /app/db
COPY config.py /app/config.py

CMD ["python", "scheduler/scheduler.py"]
