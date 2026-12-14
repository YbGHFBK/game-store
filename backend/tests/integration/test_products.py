from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.modules.catalog.models.product import Product
from app.modules.catalog.models.reference import Category
from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.product import (
  ProductCreate,
  ProductRead,
  ProductUpdate,
)
from app.modules.identity.models.user import User

DATA = {"title": "Test", "slug": "test", "product_type": "game"}


@pytest.fixture
def owner(db_session):
  user = User(
    username="product-owner", email="products@example.com", password_hash="unused"
  )
  db_session.add(user)
  db_session.flush()
  return user


@pytest.mark.parametrize(
  "changes",
  [
    {"price": -1},
    {"discount_percent": -1},
    {"discount_percent": 101},
    {"status": "unknown"},
    {"slug": "invalid slug"},
    {"developer_id": -1},
    {"product_type": "invalid"},
    {"owner_user_id": -1},
    {"publisher_id": -1},
  ],
)
def test_product_constraints(db_session, owner, changes):
  item = Product(**({"owner_user_id": owner.id, **DATA} | changes))
  with pytest.raises(IntegrityError), db_session.begin_nested():
    db_session.add(item)
    db_session.flush()


def test_product_relations(db_session, owner):
  category = Category(name="Puzzle", slug="puzzle")
  db_session.add(category)
  db_session.flush()
  repo = ProductRepository(db_session)
  data = ProductCreate(
    **DATA,
    category_ids=[category.id],
    price="19.99",
    requirements=[{"platform": "PC", "requirement_type": "minimum", "memory_mb": 128}],
  )
  item = repo.create(owner.id, data)
  db_session.refresh(item)
  assert item.price == Decimal("19.99")
  assert item.status == "draft"
  assert repo.list_products(item.status) == [item]
  dto = ProductRead.model_validate(item)
  assert dto.category_ids == [category.id]
  assert dto.requirements[0].memory_mb == 128
  assert "owner_user_id" not in dto.model_dump()
  with pytest.raises(IntegrityError), db_session.begin_nested():
    repo.create(owner.id, data)


@pytest.mark.parametrize(
  "fields",
  [
    {"price": "1.001"},
    {"status": "published"},
    {"owner_user_id": 1},
    {"slug": None},
    {},
  ],
)
def test_reject_invalid_updates(fields):
  with pytest.raises(ValidationError):
    ProductUpdate(**fields)
