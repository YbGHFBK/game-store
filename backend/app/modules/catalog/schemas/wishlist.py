from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class WishlistAdd(BaseModel):
  model_config = ConfigDict(extra="forbid")
  product_id: int = Field(gt=0, le=2**63 - 1)


class WishlistEntry(BaseModel):
  product_id: int
  added_at: datetime
  available: bool
  title: str | None = None
  final_price: Decimal | None = None
