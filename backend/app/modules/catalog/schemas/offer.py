from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modules.catalog.types import ProductStatus


class ProductOffer(BaseModel):
  """Immutable price snapshot for internal consumers."""

  model_config = ConfigDict(frozen=True)
  id: int
  title: str
  status: ProductStatus
  original_price: Decimal
  discount_percent: int
  final_price: Decimal
  available: bool
