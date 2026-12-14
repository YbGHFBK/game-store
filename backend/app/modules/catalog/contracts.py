"""Public catalog operations. The calling use case owns the transaction."""

from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.modules.catalog.repositories.product import (
  ProductRepository,
  UnknownCategoryError,
)
from app.modules.catalog.schemas.product import ProductCreate, ProjectRead


def create_draft(db: Session, owner_id: int, data: ProductCreate) -> ProjectRead:
  try:
    item = ProductRepository(db).create(owner_id, data)
  except UnknownCategoryError as exc:
    raise DomainError("Invalid or repeated category") from exc
  return ProjectRead.model_validate(item)


def read_projects(db: Session, ids: list[int]) -> list[ProjectRead]:
  return [
    ProjectRead.model_validate(item) for item in ProductRepository(db).by_ids(ids)
  ]
