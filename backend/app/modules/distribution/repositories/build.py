from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.distribution.models.product_file import ProductFile


class BuildRepository:
  def __init__(self, db: Session):
    self.db = db

  def get(
    self, file_id: int, *, lock: bool = False, project_id: int | None = None
  ) -> ProductFile:
    stmt = select(ProductFile).where(ProductFile.id == file_id)
    if project_id is not None:
      stmt = stmt.where(ProductFile.product_id == project_id)
    if lock:
      stmt = stmt.with_for_update().execution_options(populate_existing=True)
    item = self.db.scalar(stmt)
    if item is None:
      raise NotFound("File unavailable")
    return item

  def versions(
    self, product_id: int, *, active_only: bool = True, platform: str | None = None
  ) -> list[ProductFile]:
    stmt = select(ProductFile).where(ProductFile.product_id == product_id)
    if active_only:
      stmt = stmt.where(ProductFile.is_active)
    if platform:
      stmt = stmt.where(ProductFile.platform == platform.lower())
    return list(self.db.scalars(stmt.order_by(ProductFile.id.desc())))

  def save(self, item: ProductFile) -> None:
    self.db.add(item)
    self.db.flush()

  def deactivate(self, item: ProductFile) -> None:
    item.is_active = False
    self.db.flush()

  def inactive(self, offset: int, limit: int) -> list[ProductFile]:
    stmt = (
      select(ProductFile)
      .where(ProductFile.is_active.is_(False))
      .order_by(ProductFile.id.desc())
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))
