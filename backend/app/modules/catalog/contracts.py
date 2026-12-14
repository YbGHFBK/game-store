from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.modules.catalog.repositories.product import (
  ProductRepository,
  UnknownCategoryError,
)
from app.modules.catalog.schemas.product import (
  ProductCreate,
  ProductUpdate,
  ProjectRead,
)
from app.modules.catalog.services.product import edit_product, get_product


def create_draft(db: Session, owner_id: int, data: ProductCreate) -> ProjectRead:
  try:
    item = ProductRepository(db).create(owner_id, data)
  except UnknownCategoryError as exc:
    raise DomainError("Invalid or repeated category") from exc
  # Read database-normalized money and relationship ordering before serialization.
  db.refresh(item)
  return ProjectRead.model_validate(item)


def read_projects(db: Session, ids: list[int]) -> list[ProjectRead]:
  return [
    ProjectRead.model_validate(item) for item in ProductRepository(db).by_ids(ids)
  ]


def read_project(db: Session, product_id: int, *, lock: bool = False) -> ProjectRead:
  return ProjectRead.model_validate(get_product(db, product_id, lock=lock))


def update_project(db: Session, product_id: int, data: ProductUpdate) -> ProjectRead:
  item = get_product(db, product_id)
  edit_product(db, item, data)
  db.refresh(item)
  return ProjectRead.model_validate(item)


def change_owner(db: Session, product_id: int, owner_id: int) -> None:
  """Called under the product row lock held by Projects."""
  item = get_product(db, product_id, lock=True)
  item.owner_user_id = owner_id
  db.flush()
