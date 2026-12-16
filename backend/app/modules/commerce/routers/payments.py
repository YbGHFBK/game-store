from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.payment import PaymentRead, PaymentRequest
from app.modules.commerce.services import payment
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/orders/{order_id}/payments", tags=["Payments"])


@router.post("", response_model=PaymentRead)
def pay(order_id: int, data: PaymentRequest, db: DbSession, user: CurrentUser):
  return payment.pay(db, user.id, order_id, data.idempotency_key, data.payment_method)


@router.get("", response_model=list[PaymentRead])
def history(
  order_id: int,
  db: DbSession,
  user: CurrentUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return payment.history(db, user.id, order_id, offset, limit)
