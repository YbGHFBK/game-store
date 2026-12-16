from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models.reference import (
  Category,
  Developer,
  Publisher,
)

ReferenceModel = TypeVar(
  "ReferenceModel",
  Developer,
  Publisher,
  Category,
)


class ReferenceRepository(Generic[ReferenceModel]):
  def __init__(
    self,
    session: Session,
    model: type[ReferenceModel],
  ) -> None:
    self.session = session
    self.model = model

  def get_by_id(self, item_id: int) -> ReferenceModel | None:
    return self.session.get(self.model, item_id)

  def get_list(
    self,
    *,
    search: str | None = None,
    offset: int = 0,
    limit: int = 50,
  ) -> list[ReferenceModel]:
    statement = select(self.model)

    if search:
      statement = statement.where(self.model.name.icontains(search, autoescape=True))

    statement = (
      statement.order_by(self.model.name, self.model.id).offset(offset).limit(limit)
    )

    return list(self.session.scalars(statement))

  def create(self, data: dict) -> ReferenceModel:
    item = self.model(**data)

    self.session.add(item)
    self.session.flush()

    return item

  def update(
    self,
    item: ReferenceModel,
    data: dict,
  ) -> ReferenceModel:
    for field, value in data.items():
      setattr(item, field, value)

    self.session.flush()

    return item

  def delete(self, item: ReferenceModel) -> None:
    self.session.delete(item)
    self.session.flush()
