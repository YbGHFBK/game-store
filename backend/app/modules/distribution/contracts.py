from sqlalchemy.orm import Session

from app.modules.distribution.repositories.library import LibraryRepository


def has_entitlement(db: Session, user_id: int, product_id: int) -> bool:
  return bool(owned_products(db, user_id, [product_id]))


def owned_products(db: Session, user_id: int, ids: list[int]) -> set[int]:
  return LibraryRepository(db).owned(user_id, ids) if ids else set()
