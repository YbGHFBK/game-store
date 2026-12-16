from sqlalchemy.orm import Session

from app.modules.commerce.models.order import Order
from app.modules.commerce.repositories.cart import CartRepository
from app.modules.commerce.services.order import transition
from app.modules.distribution.contracts import grant_entitlement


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
