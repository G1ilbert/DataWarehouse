"""Promotions — read-only, lists active promos สำหรับ POS UI."""
from __future__ import annotations

from datetime import date as date_cls

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_db
from ..models import Promotion

router = APIRouter(prefix="/api/promotions", tags=["promotions"])


@router.get("")
async def list_promotions(
    active_on: date_cls | None = Query(default=None, description="default: today"),
    db: AsyncSession = Depends(get_db),
):
    d = active_on or date_cls.today()
    stmt = select(Promotion).where(
        or_(Promotion.start_date.is_(None), Promotion.start_date <= d),
        or_(Promotion.end_date.is_(None),   Promotion.end_date   >= d),
    ).order_by(Promotion.promotion_id)
    return (await db.execute(stmt)).scalars().all()
