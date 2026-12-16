from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.distribution.repositories.build import BuildRepository
from app.modules.distribution.repositories.library import LibraryRepository
from app.modules.distribution.services.storage import resolve_key


def has_entitlement(db: Session, user_id: int, product_id: int) -> bool:
  return bool(owned_products(db, user_id, [product_id]))


def owned_products(db: Session, user_id: int, ids: list[int]) -> set[int]:
  return LibraryRepository(db).owned(user_id, ids) if ids else set()


def grant_entitlement(
  db: Session, *, user_id: int, product_id: int, order_item_id: int
) -> None:
  """Called by Commerce for a successful payment. The caller owns the transaction."""
  LibraryRepository(db).add(user_id, product_id, order_item_id)


def has_active_build(db: Session, product_id: int) -> bool:
  root = get_settings().storage_root
  for item in BuildRepository(db).versions(product_id):
    path = resolve_key(root, item.file_path)
    if path.is_file() and path.stat().st_size == item.file_size:
      return True
  return False
