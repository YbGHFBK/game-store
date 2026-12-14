from typing import Generic

from sqlalchemy.orm import Session

from app.modules.catalog.repositories.reference import (
  ReferenceModel,
  ReferenceRepository,
)


class ReferenceNotFoundError(Exception):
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
