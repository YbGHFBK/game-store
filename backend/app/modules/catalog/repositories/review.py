from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.catalog.models.review import Review


class ReviewRepository:
  def __init__(self, db: Session):
    self.db = db

  def page(self, product_id: int, offset: int, limit: int) -> list[Review]:
    stmt = (
      select(Review)
      .where(Review.product_id == product_id, Review.is_visible)
      .order_by(Review.id.desc())
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))

  def locked(self, review_id: int, *, author_id: int | None = None) -> Review:
    stmt = select(Review).where(Review.id == review_id)
    if author_id is not None:
      stmt = stmt.where(Review.user_id == author_id)
    item = self.db.scalar(
      stmt.with_for_update().execution_options(populate_existing=True)
    )
    if item is None:
      raise NotFound("Review not found")
    return item

  def save(self, item: Review) -> None:
    self.db.add(item)
    self.db.flush()

  def remove(self, item: Review) -> None:
    self.db.delete(item)

  def admin_page(self, visible: bool | None, offset: int, limit: int) -> list[Review]:
    stmt = select(Review)
    if visible is not None:
      stmt = stmt.where(Review.is_visible == visible)
    return list(
      self.db.scalars(stmt.order_by(Review.id.desc()).offset(offset).limit(limit))
    )

  def user_ratings(self, user_id: int) -> dict[int, int]:
    statement = select(
      Review.product_id,
      Review.rating,
    ).where(
      Review.user_id == user_id,
      Review.is_visible,
    )

    return {product_id: rating for product_id, rating in self.db.execute(statement)}
