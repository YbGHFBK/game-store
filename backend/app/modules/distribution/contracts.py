from sqlalchemy.orm import Session

from app.modules.distribution.repositories.library import LibraryRepository


def has_entitlement(db: Session, user_id: int, product_id: int) -> bool:
  return bool(owned_products(db, user_id, [product_id]))


def owned_products(db: Session, user_id: int, ids: list[int]) -> set[int]:
  return LibraryRepository(db).owned(user_id, ids) if ids else set()


def grant_entitlement(
  db: Session, *, user_id: int, product_id: int, order_item_id: int
) -> None:
  """Called by Commerce for a successful payment. The caller owns the transaction."""
  LibraryRepository(db).add(user_id, product_id, order_item_id)
