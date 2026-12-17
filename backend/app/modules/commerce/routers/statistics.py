from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.statistics import (
  DailySales,
  Period,
  ProductSales,
  TopQuery,
  Totals,
)
from app.modules.commerce.services import statistics
from app.modules.identity.dependencies import require_admin

router = APIRouter(
  prefix="/admin/statistics",
  tags=["Admin statistics"],
  dependencies=[Depends(require_admin)],
)


@router.get("/summary")
def summary(db: DbSession, period: Annotated[Period, Query()]) -> Totals:
  return statistics.summary(db, period)


@router.get("/sales")
def sales(db: DbSession, period: Annotated[Period, Query()]) -> list[DailySales]:
  return statistics.sales(db, period)


@router.get("/top-products")
def top(db: DbSession, period: Annotated[TopQuery, Query()]) -> list[ProductSales]:
  return statistics.top_products(db, period)
