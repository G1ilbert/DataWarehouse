"""Orders — create new POS order (atomic) + read queries.

Design notes:
- ไม่มี FK ใน DB ตาม Kimball / Inmon — application validates แทน:
    * branch_id / channel_id / promotion_id / menu_ids must exist
    * promotion (ถ้าไม่ใช่ PR000) ต้อง active ตามวันที่
- POST atomic: orders + order_items insert ภายใต้ transaction เดียว
- ราคา total คำนวณ server-side จาก menu_items.base_price + promotions.discount_pct
  (ไม่เชื่อราคาที่ส่งมาจาก client — กัน price tampering)
"""
from __future__ import annotations

import secrets
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_db
from ..models import (
    Branch, Channel, MenuItem, Order, OrderItem, Promotion,
    OrderCreate, OrderItemOut, OrderOut,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])

TWO_PLACES = Decimal("0.01")


def _q(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _gen_order_id(ts: datetime) -> str:
    # sortable + collision-safe; ETL ไม่ได้สนใจ format นี้
    return f"ORD-{ts.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}"


# ===========================================================================
# POST /api/orders
# ===========================================================================
@router.post("", response_model=OrderOut, status_code=201)
async def create_order(req: OrderCreate, db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    today = now.date()

    # ----- validate references (no FK → check at app layer) -----
    branch = await db.get(Branch, req.branch_id)
    if not branch:
        raise HTTPException(422, f"unknown branch_id: {req.branch_id}")

    channel = await db.get(Channel, req.channel_id)
    if not channel:
        raise HTTPException(422, f"unknown channel_id: {req.channel_id}")

    promo = await db.get(Promotion, req.promotion_id)
    if not promo:
        raise HTTPException(422, f"unknown promotion_id: {req.promotion_id}")
    if promo.start_date and promo.end_date and not (promo.start_date <= today <= promo.end_date):
        raise HTTPException(
            422,
            f"promotion '{promo.promo_name}' not active on {today} "
            f"(valid {promo.start_date} → {promo.end_date})",
        )

    menu_ids = [it.menu_id for it in req.items]
    menus_q = await db.execute(select(MenuItem).where(MenuItem.menu_id.in_(menu_ids)))
    menus = menus_q.scalars().all()
    menu_map = {m.menu_id: m for m in menus}
    missing = set(menu_ids) - set(menu_map)
    if missing:
        raise HTTPException(422, f"unknown menu_ids: {sorted(missing)}")

    # ----- build order + items (single transaction) -----
    order_id = _gen_order_id(now)
    discount_pct = Decimal(promo.discount_pct)

    db.add(Order(
        order_id=order_id,
        branch_id=req.branch_id,
        channel_id=req.channel_id,
        promotion_id=req.promotion_id,
        order_timestamp=now,
    ))

    items_out: list[OrderItemOut] = []
    total = Decimal("0")
    for line_no, line in enumerate(req.items, start=1):
        menu = menu_map[line.menu_id]
        unit_price      = Decimal(menu.base_price)
        discount_amount = _q(unit_price * discount_pct / Decimal("100"))
        line_total      = _q((unit_price - discount_amount) * line.qty)
        total          += line_total

        item_id = f"{order_id}-{line_no:02d}"
        db.add(OrderItem(
            order_item_id=item_id,
            order_id=order_id,
            menu_id=line.menu_id,
            qty=line.qty,
            unit_price=unit_price,
            discount_amount=discount_amount,
        ))
        items_out.append(OrderItemOut(
            order_item_id=item_id,
            menu_id=line.menu_id,
            qty=line.qty,
            unit_price=unit_price,
            discount_amount=discount_amount,
            line_total=line_total,
        ))

    await db.commit()

    return OrderOut(
        order_id=order_id,
        branch_id=req.branch_id,
        channel_id=req.channel_id,
        promotion_id=req.promotion_id,
        order_timestamp=now,
        total_amount=_q(total),
        items=items_out,
    )


# ===========================================================================
# GET /api/orders/{order_id}
# ===========================================================================
@router.get("/{order_id}", response_model=OrderOut)
async def get_order(order_id: str, db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(404, f"order {order_id} not found")
    items_q = await db.execute(select(OrderItem).where(OrderItem.order_id == order_id))
    items = items_q.scalars().all()

    items_out: list[OrderItemOut] = []
    total = Decimal("0")
    for it in items:
        line_total = _q((Decimal(it.unit_price) - Decimal(it.discount_amount)) * it.qty)
        total += line_total
        items_out.append(OrderItemOut(
            order_item_id=it.order_item_id,
            menu_id=it.menu_id,
            qty=it.qty,
            unit_price=it.unit_price,
            discount_amount=it.discount_amount,
            line_total=line_total,
        ))

    return OrderOut(
        order_id=order.order_id,
        branch_id=order.branch_id,
        channel_id=order.channel_id,
        promotion_id=order.promotion_id,
        order_timestamp=order.order_timestamp,
        total_amount=_q(total),
        items=items_out,
    )


# ===========================================================================
# GET /api/orders?branch_id=&date=&limit=
# ===========================================================================
@router.get("", response_model=list[OrderOut])
async def list_orders(
    branch_id: str | None = Query(default=None),
    date_filter: date | None = Query(default=None, alias="date"),
    limit: int = Query(default=50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Order)
    if branch_id:
        stmt = stmt.where(Order.branch_id == branch_id)
    if date_filter:
        # filter by date portion of timestamp
        from sqlalchemy import func
        stmt = stmt.where(func.date(Order.order_timestamp) == date_filter)
    stmt = stmt.order_by(Order.order_timestamp.desc()).limit(limit)

    orders = (await db.execute(stmt)).scalars().all()
    if not orders:
        return []

    order_ids = [o.order_id for o in orders]
    items_q = await db.execute(
        select(OrderItem).where(OrderItem.order_id.in_(order_ids))
    )
    items_by_order: dict[str, list[OrderItem]] = {}
    for it in items_q.scalars().all():
        items_by_order.setdefault(it.order_id, []).append(it)

    out: list[OrderOut] = []
    for o in orders:
        items_out: list[OrderItemOut] = []
        total = Decimal("0")
        for it in items_by_order.get(o.order_id, []):
            line_total = _q((Decimal(it.unit_price) - Decimal(it.discount_amount)) * it.qty)
            total += line_total
            items_out.append(OrderItemOut(
                order_item_id=it.order_item_id,
                menu_id=it.menu_id,
                qty=it.qty,
                unit_price=it.unit_price,
                discount_amount=it.discount_amount,
                line_total=line_total,
            ))
        out.append(OrderOut(
            order_id=o.order_id,
            branch_id=o.branch_id,
            channel_id=o.channel_id,
            promotion_id=o.promotion_id,
            order_timestamp=o.order_timestamp,
            total_amount=_q(total),
            items=items_out,
        ))
    return out
