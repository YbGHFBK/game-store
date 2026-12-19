from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.catalog.models.product import (
  Product,
  SystemRequirement,
  product_categories,
)
from app.modules.catalog.models.reference import Category
from app.modules.catalog.models.review import Review
from app.modules.catalog.schemas.product import ProductCreate, ProductUpdate
from app.modules.catalog.schemas.search import CatalogQuery
from app.modules.catalog.types import ProductStatus, ProductType


class UnknownCategoryError(Exception):
  pass


def rated_products(*, rank: bool = False):
  stats = (
    select(
      Review.product_id,
      func.count().label("votes"),
      func.avg(Review.rating).label("average"),
      func.sum(Review.rating).label("points"),
    )
    .where(Review.is_visible)
    .group_by(Review.product_id)
    .subquery()
  )
  votes = func.coalesce(stats.c.votes, 0)
  stmt = (
    select(Product, func.round(stats.c.average, 2), votes)
    .outerjoin(stats, stats.c.product_id == Product.id)
    .where(Product.status == ProductStatus.PUBLISHED)
  )
  if rank:
    # Each visible rating contributes once, independently of the current search.
    global_mean = (
      select(func.avg(Review.rating))
      .join(Product, Product.id == Review.product_id)
      .where(Review.is_visible, Product.status == ProductStatus.PUBLISHED)
      .correlate(None)
      .scalar_subquery()
    )
    weight = 50
    score = (func.coalesce(stats.c.points, 0) + weight * global_mean) / (votes + weight)
    stmt = stmt.order_by(score.desc())
  return stmt


class ProductRepository:
  def __init__(self, db: Session):
    self.db = db

  def get(self, product_id: int, *, lock: bool = False) -> Product | None:
    stmt = select(Product).where(Product.id == product_id)
    if lock:
      stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return self.db.scalar(stmt)

  def list_products(
    self, status: ProductStatus | None = None, *, offset: int = 0, limit: int = 50
  ) -> list[Product]:
    stmt = select(Product).order_by(Product.id)
    if status is not None:
      stmt = stmt.where(Product.status == status)
    return list(self.db.scalars(stmt.offset(offset).limit(limit)))

  def create(self, owner_id: int, data: ProductCreate) -> Product:
    item = Product(owner_user_id=owner_id)
    self.update(item, data)
    return item

  def update(self, item: Product, data: ProductCreate | ProductUpdate) -> None:
    values = data.model_dump(exclude_unset=isinstance(data, ProductUpdate))
    ids = values.pop("category_ids", None)
    requirements = values.pop("requirements", None)
    if ids is not None:
      categories = list(self.db.scalars(select(Category).where(Category.id.in_(ids))))
      if len(categories) != len(ids):
        raise UnknownCategoryError
      item.categories = categories
    for key, value in values.items():
      setattr(item, key, value)
    if requirements is not None:
      # Remove previous rows before reusing a platform/type pair.
      if item.id is not None:
        item.requirements.clear()
        self.db.flush()
      item.requirements = [SystemRequirement(**entry) for entry in requirements]
    self.db.add(item)
    self.db.flush()

  def by_ids(self, ids: list[int]) -> list[Product]:
    return list(
      self.db.scalars(select(Product).where(Product.id.in_(ids)).order_by(Product.id))
    )

  def published(self, query: CatalogQuery):
    stmt = rated_products(rank=query.sort == "rating")
    if query.search:
      stmt = stmt.where(Product.title.icontains(query.search, autoescape=True))
    if query.product_type:
      stmt = stmt.where(Product.product_type == query.product_type)
    if query.category:
      stmt = stmt.where(Product.categories.any(Category.slug == query.category))
    # PostgreSQL round(numeric, 2) matches ROUND_HALF_UP on nonnegative prices.
    payable = func.round(Product.price * (100 - Product.discount_percent) / 100, 2)
    if query.min_price is not None:
      stmt = stmt.where(payable >= query.min_price)
    if query.max_price is not None:
      stmt = stmt.where(payable <= query.max_price)
    sort = {
      "title": Product.title,
      "price_asc": payable,
      "price_desc": payable.desc(),
      "newest": Product.created_at.desc(),
    }
    if query.sort not in {"id", "rating"}:
      stmt = stmt.order_by(sort[query.sort])
    stmt = stmt.order_by(Product.id)
    return list(
      self.db.execute(stmt.offset((query.page - 1) * query.limit).limit(query.limit))
    )

  def published_by_id(self, product_id: int) -> Product | None:
    return self.db.scalar(
      select(Product).where(
        Product.id == product_id, Product.status == ProductStatus.PUBLISHED
      )
    )

  def rated_by_id(self, product_id: int):
    return self.db.execute(
      rated_products().where(Product.id == product_id)
    ).one_or_none()

  def rated_by_ids(self, ids: list[int]):
    if not ids:
      return []

    statement = rated_products().where(Product.id.in_(ids))

    return list(self.db.execute(statement))

  def offer_rows(self, ids: list[int], *, lock: bool):
    stmt = (
      select(
        Product.id,
        Product.title,
        Product.status,
        Product.price,
        Product.discount_percent,
      )
      .where(Product.id.in_(ids))
      .order_by(Product.id)
    )
    if lock:
      stmt = stmt.with_for_update()
    return self.db.execute(stmt).all()

  def owner_id(self, product_id: int, *, lock: bool = False) -> int | None:
    stmt = select(Product.owner_user_id).where(Product.id == product_id)
    if lock:
      stmt = stmt.with_for_update()
    return self.db.scalar(stmt)

  def published_type(self, product_id: int) -> ProductType | None:
    return self.db.scalar(
      select(Product.product_type).where(
        Product.id == product_id, Product.status == ProductStatus.PUBLISHED
      )
    )

  def similarity_features(
    self, product_type: ProductType
  ) -> tuple[dict[int, set[int]], dict[int, set[str]]]:
    # Separate projections avoid both per-product loads and a categories x platforms join.
    ids = select(Product.id).where(
      Product.status == ProductStatus.PUBLISHED, Product.product_type == product_type
    )
    categories: dict[int, set[int]] = {}
    platforms: dict[int, set[str]] = {}
    links = product_categories.c
    for pid, category in self.db.execute(
      select(links.product_id, links.category_id).where(links.product_id.in_(ids))
    ):
      categories.setdefault(pid, set()).add(category)
    req = SystemRequirement
    for pid, name in self.db.execute(
      select(req.product_id, req.platform).where(req.product_id.in_(ids))
    ):
      if name.strip():
        platforms.setdefault(pid, set()).add(name.strip().casefold())
    return categories, platforms

  def published_types(self) -> dict[int, ProductType]:
    statement = select(
      Product.id,
      Product.product_type,
    ).where(Product.status == ProductStatus.PUBLISHED)

    return {
      product_id: product_type
      for product_id, product_type in self.db.execute(statement)
    }

  def recommendation_fallback(
    self,
    product_type: ProductType,
    candidate_ids: list[int],
    limit: int,
  ):
    if not candidate_ids:
      return []

    statement = (
      rated_products(rank=True)
      .where(
        Product.product_type == product_type,
        Product.id.in_(candidate_ids),
      )
      .order_by(Product.id)
      .limit(limit)
    )

    return list(self.db.execute(statement))
