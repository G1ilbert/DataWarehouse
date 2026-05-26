"""Bearhouse POS API entry point.

Run:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Swagger UI:  http://localhost:8000/docs
ReDoc:       http://localhost:8000/redoc
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import engine
from .routers import branches, channels, menu, orders, promotions


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(branches.router)
app.include_router(channels.router)
app.include_router(menu.router)
app.include_router(promotions.router)
app.include_router(orders.router)


@app.get("/health")
async def health():
    """Liveness probe."""
    return {"status": "ok", "version": settings.api_version}


@app.get("/")
async def root():
    return {
        "service": settings.api_title,
        "version": settings.api_version,
        "docs": "/docs",
    }
