from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.statistics import Period, Totals
from app.modules.commerce.services.statistics import project_totals
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(tags=["Project statistics"])


@router.get("/projects/{product_id}/statistics")
def sales(
  product_id: int, period: Annotated[Period, Query()], db: DbSession, user: CurrentUser
) -> Totals:
  return project_totals(db, period, product_id, user.id)
