from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.db.transaction import transaction
from app.modules.catalog.models.review import Review
from app.modules.catalog.repositories.review import ReviewRepository
from app.modules.catalog.schemas.review import ReviewCreate, ReviewEdit
from app.modules.catalog.services.product import public_product
from app.modules.distribution.contracts import has_entitlement


def require_purchase(db: Session, user_id: int, product_id: int) -> None:
  if not has_entitlement(db, user_id, product_id):
    raise Forbidden("A license is required to review this product")


def listing(db: Session, pid: int, offset: int, limit: int) -> list[Review]:
  public_product(db, pid)
  return ReviewRepository(db).page(pid, offset, limit)


def create(db: Session, uid: int, pid: int, data: ReviewCreate) -> Review:
  with transaction(db):
    public_product(db, pid)
    require_purchase(db, uid, pid)
    item = Review(user_id=uid, product_id=pid, rating=data.rating, content=data.content)
    ReviewRepository(db).save(item)
    return item


def edit(db: Session, uid: int, review_id: int, data: ReviewEdit) -> Review:
  with transaction(db):
    item = ReviewRepository(db).locked(review_id, author_id=uid)
    require_purchase(db, uid, item.product_id)
    if data.rating is not None:
      item.rating = data.rating
    if data.content is not None:
      item.content = data.content
    return item


def remove(db: Session, uid: int, review_id: int) -> None:
  with transaction(db):
    repo = ReviewRepository(db)
    repo.remove(repo.locked(review_id, author_id=uid))


def moderate(db: Session, review_id: int, visible: bool) -> Review:
  with transaction(db):
    item = ReviewRepository(db).locked(review_id)
    item.is_visible = visible
    return item


def admin_page(
  db: Session, visible: bool | None, offset: int, limit: int
) -> list[Review]:
  return ReviewRepository(db).admin_page(visible, offset, limit)
