from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import get_offer, get_offers
from app.modules.commerce.repositories.cart import CartRepository
from app.modules.commerce.schemas.cart import CartLine, CartRead
from app.modules.distribution.contracts import has_entitlement
from app.modules.identity.contracts import lock_account


def add(db: Session, user_id: int, product_id: int) -> None:
  with transaction(db):
    lock_account(db, user_id)
    repo = CartRepository(db)
    cart = repo.get_or_create(user_id)
    offer = get_offer(db, product_id, lock=True)
    if offer is None or not offer.available:
      raise NotFound("Product not found")
    if has_entitlement(db, user_id, product_id):
      raise DomainError("Product already owned")
    if product_id in repo.ids(cart):
      raise DomainError("Product already in cart")
    repo.add(cart, product_id)


def read(db: Session, user_id: int) -> CartRead:
  repo = CartRepository(db)
  cart = repo.get(user_id)
  ids = repo.ids(cart) if cart else []
  offers = get_offers(db, ids)
  items = []
  total = Decimal("0.00")
  for pid in ids:
    offer = offers.get(pid)
    if not offer or not offer.available:
      items.append(CartLine(product_id=pid, available=False))
      continue
    total += offer.final_price
    items.append(
      CartLine(
        product_id=pid, title=offer.title, final_price=offer.final_price, available=True
      )
    )
  return CartRead(items=items, total_amount=total)


def remove(db: Session, user_id: int, product_id: int | None = None) -> None:
  with transaction(db):
    lock_account(db, user_id)
    repo = CartRepository(db)
    cart = repo.get(user_id, lock=True)
    ids = [product_id] if product_id is not None else None
    if cart and repo.remove(cart, ids):
      return
    if product_id is not None:
      raise NotFound("Cart item not found")
