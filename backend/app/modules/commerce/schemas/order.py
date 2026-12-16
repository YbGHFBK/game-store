from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class Checkout(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  idempotency_key: str = Field(
    min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9._:-]+$"
  )


class OrderLine(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  product_id: int
  product_title: str
  original_price: Decimal
  discount_percent: int
  final_price: Decimal


class OrderRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  status: str
  currency: str
  total_amount: Decimal
  items: list[OrderLine]
  created_at: datetime
  updated_at: datetime


class AdminOrderRead(OrderRead):
  user_id: int
