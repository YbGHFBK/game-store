from typing import Generic

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.catalog.repositories.reference import (
  ReferenceModel,
  ReferenceRepository,
)
from app.modules.catalog.schemas.reference import (
  CategoryWrite,
  CompanyWrite,
)


class ReferenceNotFoundError(Exception):
  pass


class ReferenceAlreadyExistsError(Exception):
  pass


class ReferenceInUseError(Exception):
  pass


class ReferenceService(Generic[ReferenceModel]):
  def __init__(
    self,
    session: Session,
    model: type[ReferenceModel],
  ) -> None:
    self.session = session
    self.repository = ReferenceRepository(session, model)

  def get_by_id(self, item_id: int) -> ReferenceModel:
    item = self.repository.get_by_id(item_id)

    if item is None:
      raise ReferenceNotFoundError

    return item

  def get_list(
    self,
    *,
    search: str | None = None,
    offset: int = 0,
    limit: int = 50,
  ) -> list[ReferenceModel]:
    return self.repository.get_list(
      search=search,
      offset=offset,
      limit=limit,
    )

  def create(
    self,
    data: CompanyWrite | CategoryWrite,
  ) -> ReferenceModel:
    try:
      item = self.repository.create(data.model_dump(mode="json"))

      self.session.commit()

    except IntegrityError as exc:
      self.session.rollback()

      if isinstance(exc.orig, UniqueViolation):
        raise ReferenceAlreadyExistsError from exc

      raise

    return item

  def update(
    self,
    item_id: int,
    data: CompanyWrite | CategoryWrite,
  ) -> ReferenceModel:
    item = self.get_by_id(item_id)

    try:
      self.repository.update(
        item,
        data.model_dump(mode="json"),
      )

      self.session.commit()

    except IntegrityError as exc:
      self.session.rollback()

      if isinstance(exc.orig, UniqueViolation):
        raise ReferenceAlreadyExistsError from exc

      raise

    return item

  def delete(self, item_id: int) -> None:
    item = self.get_by_id(item_id)

    try:
      self.repository.delete(item)
      self.session.commit()

    except IntegrityError as exc:
      self.session.rollback()

      if isinstance(exc.orig, ForeignKeyViolation):
        raise ReferenceInUseError from exc

      raise
