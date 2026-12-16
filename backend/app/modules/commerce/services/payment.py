from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.db.transaction import transaction
from app.modules.commerce.models.order import Order
from app.modules.commerce.models.payment import Payment
from app.modules.commerce.repositories.cart import CartRepository
from app.modules.commerce.repositories.order import OrderRepository
from app.modules.commerce.repositories.payment import PaymentRepository
from app.modules.commerce.services.mock_provider import MockMethod, charge
from app.modules.commerce.services.order import eligible_offers, transition
from app.modules.distribution.contracts import grant_entitlement
from app.modules.identity.contracts import lock_account


def finalize(db: Session, order: Order) -> None:
  """Apply a successful charge inside the payment transaction, without committing."""
  transition(order, "paid")
  for item in order.items:
    grant_entitlement(
      db, user_id=order.user_id, product_id=item.product_id, order_item_id=item.id
    )
  carts = CartRepository(db)
  cart = carts.get(order.user_id, lock=True)
  if cart:
    carts.remove(cart, [item.product_id for item in order.items])


def pay(
  db: Session, user_id: int, order_id: int, key: str, method: MockMethod = "mock"
) -> Payment:
  """Lock buyer then order. Only a normal return commits the attempt and its effects."""
  with transaction(db):
    lock_account(db, user_id)
    order = OrderRepository(db).get(user_id, order_id, lock=True)
    payments = PaymentRepository(db)
    previous = payments.by_key(order_id, key)
    if previous is not None:
      if previous.payment_method != method:
        raise DomainError("Payment key already used for a different method")
      return previous
    successful = payments.successful(order_id)
    if successful is not None:
      return successful
    if order.status != "pending":
      raise DomainError("Order is not payable")
    # Recheck availability and ownership, keeping the price fixed at checkout.
    eligible_offers(db, user_id, [item.product_id for item in order.items])
    payment = payments.create(order_id, order.total_amount, method, key)
    charge(payment)
    if payment.status == "succeeded":
      finalize(db, order)
    return payment


def history(
  db: Session, user_id: int, order_id: int, offset: int, limit: int
) -> list[Payment]:
  OrderRepository(db).get(user_id, order_id)
  return PaymentRepository(db).history(order_id, offset, limit)
