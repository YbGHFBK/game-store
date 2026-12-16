from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.commerce.models.cart import Cart, CartItem


class CartRepository:
  def __init__(self, db: Session):
    self.db = db

  def get(self, user_id: int, *, lock: bool = False) -> Cart | None:
    stmt = select(Cart).where(Cart.user_id == user_id)
    if lock:
      stmt = stmt.with_for_update()
    return self.db.scalar(stmt)

  def get_or_create(self, user_id: int) -> Cart:
    """Caller holds the account lock, including for the first insert."""
    cart = self.get(user_id, lock=True)
    if cart is None:
      cart = Cart(user_id=user_id)
      self.db.add(cart)
      self.db.flush()
    return cart

  def ids(self, cart: Cart) -> list[int]:
    return list(
      self.db.scalars(
        select(CartItem.product_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.id)
      )
    )

  def add(self, cart: Cart, product_id: int) -> None:
    self.db.add(CartItem(cart_id=cart.id, product_id=product_id))
    cart.updated_at = func.now()
    self.db.flush()

  def remove(self, cart: Cart, ids: list[int] | None = None) -> int:
    stmt = delete(CartItem).where(CartItem.cart_id == cart.id)
    if ids is not None:
      stmt = stmt.where(CartItem.product_id.in_(ids))
    removed = self.db.scalars(stmt.returning(CartItem.id)).all()
    if removed:
      cart.updated_at = func.now()
    return len(removed)
