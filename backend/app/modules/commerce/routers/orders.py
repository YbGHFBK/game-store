from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.order import Checkout, OrderRead
from app.modules.commerce.services import order
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderRead)
def checkout(data: Checkout, db: DbSession, user: CurrentUser):
  return order.checkout(db, user.id, data.idempotency_key)


@router.get("", response_model=list[OrderRead])
def history(
  db: DbSession,
  user: CurrentUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return order.history(db, user.id, offset, limit)


@router.get("/{order_id}", response_model=OrderRead)
def detail(order_id: int, db: DbSession, user: CurrentUser):
  return order.detail(db, user.id, order_id)


@router.post("/{order_id}/cancel", response_model=OrderRead)
def cancel(order_id: int, db: DbSession, user: CurrentUser):
  return order.cancel(db, user.id, order_id)
