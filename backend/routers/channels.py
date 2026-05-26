"""Channels — read-only catalog (bonus endpoint สำหรับ POS UI dropdown)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_db
from ..models import Channel

router = APIRouter(prefix="/api/channels", tags=["channels"])


@router.get("")
async def list_channels(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Channel).order_by(Channel.channel_id))
    return result.scalars().all()


@router.get("/{channel_id}")
async def get_channel(channel_id: str, db: AsyncSession = Depends(get_db)):
    ch = await db.get(Channel, channel_id)
    if not ch:
        raise HTTPException(404, f"channel {channel_id} not found")
    return ch
