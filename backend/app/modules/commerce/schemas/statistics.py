from datetime import date
from decimal import Decimal
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator


class Period(BaseModel):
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
  currency: str = "RUB"


class DailySales(Totals):
  day: date
