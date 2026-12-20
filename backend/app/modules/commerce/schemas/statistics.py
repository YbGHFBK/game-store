from datetime import date
from decimal import Decimal
from typing import Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Currency = Literal["BYN", "RUB"]


class Period(BaseModel):
  currency: Currency = "BYN"
  model_config = ConfigDict(extra="forbid")
  start: AwareDatetime | None = None
  end: AwareDatetime | None = None

  @model_validator(mode="after")
  def check_interval(self) -> Self:
    if self.start and self.end and self.start >= self.end:
      raise ValueError("End must be after start")
    return self


class Totals(BaseModel):
  revenue: Decimal
  order_count: int
  currency: Currency


class DailySales(Totals):
  day: date


class TopQuery(Period):
  limit: int = Field(default=10, ge=1, le=100)


class ProductSales(BaseModel):
  product_id: int
  units: int
  revenue: Decimal
  currency: Currency
