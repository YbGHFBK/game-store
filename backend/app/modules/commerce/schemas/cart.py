from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CartAdd(BaseModel):
  model_config = ConfigDict(extra="forbid")
  product_id: int = Field(gt=0, le=2**63 - 1)


class CartLine(BaseModel):
  product_id: int
  title: str | None = None
  final_price: Decimal | None = None
  available: bool


class CartRead(BaseModel):
  items: list[CartLine]
  total_amount: Decimal
  currency: str = "BYN"
