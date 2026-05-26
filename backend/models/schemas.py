"""Request/response schemas (separate from ORM tables to keep API surface clean)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import SQLModel
from pydantic import Field


# ---------------------------------------------------------------------------
# Read models (responses)
# ---------------------------------------------------------------------------
class BranchOut(SQLModel):
    branch_id:     str
    branch_name:   str
    location_type: str
    province:      str
    region:        str


class MenuItemOut(SQLModel):
    menu_id:    str
    menu_name:  str
    category:   str
    has_mochi:  bool
    base_price: Decimal
    size:       str


class OrderItemOut(SQLModel):
    order_item_id:   str
    menu_id:         str
    qty:             int
    unit_price:      Decimal
    discount_amount: Decimal
    line_total:      Decimal


class OrderOut(SQLModel):
    order_id:        str
    branch_id:       str
    channel_id:      str
    promotion_id:    str
    order_timestamp: datetime
    total_amount:    Decimal
    items:           list[OrderItemOut]


# ---------------------------------------------------------------------------
# Write models (requests)
# ---------------------------------------------------------------------------
class OrderItemCreate(SQLModel):
    menu_id: str
    qty:     int = Field(ge=1, le=99)
    # spec includes size + add_mochi but each (drink, size) ใน catalog เป็น
    # separate menu_id อยู่แล้ว → fields นี้รับเข้ามาเพื่อ trace แต่ใช้แค่ menu_id
    # ในการคำนวณราคา (avoid client/server price drift)
    size:      Optional[str]  = None
    add_mochi: Optional[bool] = False


class OrderCreate(SQLModel):
    branch_id:     str
    channel_id:    str = Field(description="CH001=walk-in, CH002=GrabFood, CH003=LINE MAN")
    items:         list[OrderItemCreate] = Field(min_length=1, max_length=50)
    promotion_id:  str = Field(default="PR000", description="default no_promo")
