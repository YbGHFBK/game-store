from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import get_offer
from app.modules.commerce.repositories.cart import CartRepository
from app.modules.identity.contracts import lock_account


def add(db: Session, user_id: int, product_id: int) -> None:
  with transaction(db):
    lock_account(db, user_id)
    repo = CartRepository(db)
    cart = repo.get_or_create(user_id)
    offer = get_offer(db, product_id, lock=True)
    if offer is None:
      raise NotFound("Product not found")
    repo.add(cart, product_id)
