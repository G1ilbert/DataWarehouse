"""SQLModel tables — mirror schema_postgres.sql exactly.

ไม่ใช้ FK ตาม design decision (Kimball 2013, Inmon 2005) — integrity จัดการ
ที่ ETL / application layer แทน. SQLModel ใช้แทน SQLAlchemy + Pydantic
แยกกัน (Ramírez, SQLModel docs — ผู้สร้างคนเดียวกับ FastAPI)
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class Branch(SQLModel, table=True):
    __tablename__ = "branches"

    branch_id:     str = Field(primary_key=True, max_length=16)
    branch_name:   str = Field(max_length=100)
    location_type: str = Field(max_length=20)        # 'mall' | 'standalone'
    province:      str = Field(max_length=50)
    region:        str = Field(max_length=30)        # 'กรุงเทพฯ' | ...


class MenuItem(SQLModel, table=True):
    __tablename__ = "menu_items"

    menu_id:    str = Field(primary_key=True, max_length=16)
    menu_name:  str = Field(max_length=100)
    category:   str = Field(max_length=30)
    has_mochi:  bool = Field(default=False)
    base_price: Decimal = Field(max_digits=8, decimal_places=2)
    size:       str = Field(max_length=4)            # 'S' | 'M' | 'NA'


class Promotion(SQLModel, table=True):
    __tablename__ = "promotions"

    promotion_id: str = Field(primary_key=True, max_length=16)
    promo_name:   str = Field(max_length=100)
    promo_type:   str = Field(max_length=20)
    discount_pct: Decimal = Field(max_digits=5, decimal_places=2)
    start_date:   Optional[date] = None
    end_date:     Optional[date] = None


class Channel(SQLModel, table=True):
    __tablename__ = "channels"

    channel_id:   str = Field(primary_key=True, max_length=16)
    channel_name: str = Field(max_length=50)
    platform:     str = Field(max_length=20)


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    order_id:        str = Field(primary_key=True, max_length=32)
    branch_id:       str = Field(max_length=16, index=True)
    channel_id:      str = Field(max_length=16, index=True)
    promotion_id:    str = Field(max_length=16, index=True)
    order_timestamp: datetime = Field(index=True)


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    order_item_id:   str = Field(primary_key=True, max_length=40)
    order_id:        str = Field(max_length=32, index=True)
    menu_id:         str = Field(max_length=16, index=True)
    qty:             int
    unit_price:      Decimal = Field(max_digits=8, decimal_places=2)
    discount_amount: Decimal = Field(default=Decimal("0"), max_digits=8, decimal_places=2)
