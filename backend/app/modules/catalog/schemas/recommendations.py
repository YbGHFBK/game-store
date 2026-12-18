from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.catalog.schemas.product import PublicProductRead


class RecommendationQuery(BaseModel):
  model_config = ConfigDict(extra="forbid")

  limit: int = Field(default=10, ge=1, le=50)


class RecommendationItem(BaseModel):
  product: PublicProductRead
  score: float | None = Field(
    default=None,
    ge=-1,
    le=1,
    allow_inf_nan=False,
  )


class RecommendationGroup(BaseModel):
  strategy: Literal["personalized", "rating"]
  items: list[RecommendationItem]


class RecommendationsRead(BaseModel):
  games: RecommendationGroup
  software: RecommendationGroup
