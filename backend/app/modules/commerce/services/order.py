from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.db.transaction import transaction
from app.modules.catalog.contracts import get_offers
from app.modules.catalog.schemas.offer import ProductOffer
from app.modules.commerce.models.order import Order, OrderItem
from app.modules.commerce.repositories.cart import CartRepository
from app.modules.commerce.repositories.order import OrderRepository
from app.modules.distribution.contracts import owned_products
from app.modules.identity.contracts import lock_account


def eligible_offers(db: Session, user_id: int, ids: list[int]) -> list[ProductOffer]:
  if not ids:
    raise DomainError("Empty cart")
  offers = get_offers(db, ids, lock=True)
  if any(pid not in offers or not offers[pid].available for pid in ids):
    raise DomainError("Product unavailable")
  if owned_products(db, user_id, ids):
    raise DomainError("Product already owned")
  return [offers[pid] for pid in ids]


def snapshot(offers: list[ProductOffer]) -> tuple[list[OrderItem], Decimal]:
  items = [
    OrderItem(
      product_id=o.id,
      product_title=o.title,
      original_price=o.original_price,
      discount_percent=o.discount_percent,
      final_price=o.final_price,
    )
    for o in offers
  ]
  total = sum((item.final_price for item in items), Decimal("0.00"))
  if total > Decimal("9999999999.99"):
    raise DomainError("Order total exceeds limit")
  return items, total


def checkout(db: Session, user_id: int, key: str) -> Order:
  with transaction(db):
    lock_account(db, user_id)
    orders = OrderRepository(db)
    existing = orders.find(user_id, key)
    if existing is not None:
      return existing
    carts = CartRepository(db)
    cart = carts.get(user_id, lock=True)
    offers = eligible_offers(db, user_id, carts.ids(cart) if cart else [])
    items, total = snapshot(offers)
    order = Order(user_id=user_id, idempotency_key=key, total_amount=total, items=items)
    orders.save(order)
    return order


def cancel(db: Session, user_id: int, order_id: int) -> Order:
  with transaction(db):
    lock_account(db, user_id)
    order = OrderRepository(db).get(user_id, order_id, lock=True)
    transition(order, "cancelled")
    return order


def history(db: Session, user_id: int, offset: int, limit: int) -> list[Order]:
  return OrderRepository(db).history(user_id, offset, limit)


def detail(db: Session, user_id: int, order_id: int) -> Order:
  return OrderRepository(db).get(user_id, order_id)


def transition(order: Order, target: str) -> None:
  if order.status != "pending" or target not in {"paid", "cancelled"}:
    raise DomainError("Invalid order transition")
  order.status = target


def admin_page(db: Session, status: str | None, offset: int, limit: int) -> list[Order]:
  return OrderRepository(db).admin_page(status, offset, limit)
