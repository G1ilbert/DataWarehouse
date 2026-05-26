"""Menu — read-only catalog."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_db
from ..models import MenuItem, MenuItemOut

router = APIRouter(prefix="/api/menu", tags=["menu"])


@router.get("", response_model=list[MenuItemOut])
async def list_menu(
    category: str | None = Query(default=None, description="filter by category"),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(MenuItem)
    if category:
        stmt = stmt.where(MenuItem.category == category)
    stmt = stmt.order_by(MenuItem.menu_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{menu_id}", response_model=MenuItemOut)
async def get_menu_item(menu_id: str, db: AsyncSession = Depends(get_db)):
    item = await db.get(MenuItem, menu_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"menu {menu_id} not found")
    return item
