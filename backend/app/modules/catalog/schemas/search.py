from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.catalog.schemas.product import Price, PublicProductRead
from app.modules.catalog.types import ProductType


class CatalogQuery(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  page: int = Field(default=1, ge=1, le=2147483647)
  limit: int = Field(default=20, ge=1, le=100)

  sort: Literal["id", "title", "price_asc", "price_desc", "newest", "rating"] = "id"
  search: str | None = Field(default=None, min_length=1, max_length=200)
  product_type: ProductType | None = None
  category: str | None = Field(default=None, min_length=1, max_length=100)
  min_price: Price | None = None
  max_price: Price | None = None

  @model_validator(mode="after")
  def check_range(self) -> Self:
    if (
      self.min_price is not None
      and self.max_price is not None
      and self.min_price > self.max_price
    ):
      raise ValueError("Invalid price range")
    return self


class SemanticQuery(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
  )

  q: str = Field(min_length=1, max_length=500)
  limit: int = Field(default=10, ge=1, le=50)


class RankedProductRead(BaseModel):
  product: PublicProductRead
  score: float = Field(ge=-1, le=1, allow_inf_nan=False)
