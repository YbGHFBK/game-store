from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.recommendations import (
  RecommendationQuery,
  RecommendationsRead,
)
from app.modules.catalog.services.recommendations import recommendations
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(
  prefix="/recommendations",
  tags=["Recommendations"],
)


@router.get("/me", response_model=RecommendationsRead)
def personal_recommendations(
  db: DbSession,
  user: CurrentUser,
  query: Annotated[RecommendationQuery, Query()],
) -> RecommendationsRead:
  return recommendations(
    db,
    user.id,
    query.limit,
  )
