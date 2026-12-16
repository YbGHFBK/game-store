from sqlalchemy.orm import Session

from app.modules.commerce.repositories import statistics
from app.modules.commerce.schemas.statistics import (
  DailySales,
  Period,
  ProductSales,
  TopQuery,
  Totals,
)


def summary(db: Session, period: Period) -> Totals:
  return statistics.summary(db, period)


def sales(db: Session, period: Period) -> list[DailySales]:
  return statistics.daily(db, period)


def top_products(db: Session, period: TopQuery) -> list[ProductSales]:
  return statistics.top(db, period)
