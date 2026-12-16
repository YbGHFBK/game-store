from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

Rating = Annotated[int, Field(strict=True, ge=1, le=5)]
Content = Annotated[str, Field(min_length=1, max_length=5000)]


class ReviewCreate(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  rating: Rating
  content: Content


class ReviewEdit(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  rating: Rating | None = None
  content: Content | None = None

  @model_validator(mode="after")
  def check_fields(self) -> Self:
    if not self.model_fields_set or any(
      getattr(self, k) is None for k in self.model_fields_set
    ):
      raise ValueError("Provide rating or content")
    return self


class ReviewRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  product_id: int
  user_id: int
  rating: int
  content: str
  is_visible: bool
  created_at: datetime
  updated_at: datetime


class Visibility(BaseModel):
  model_config = ConfigDict(extra="forbid")
  is_visible: StrictBool
