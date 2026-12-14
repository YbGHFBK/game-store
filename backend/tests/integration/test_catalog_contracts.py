from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.api.errors import NotFound
from app.modules.catalog.contracts import get_offer, get_offers, get_owner_id
from app.modules.catalog.models.product import Product
from app.modules.catalog.types import ProductStatus


def test_offers(db_session, actor):
  uid, _ = actor("vendor")
  items = []
  for status in ProductStatus:
    item = Product(
      owner_user_id=uid,
      slug=status.value.replace("_", "-"),
      title=status.value,
      status=status,
      price=Decimal("1.01"),
      discount_percent=50,
      product_type="game",
    )
    db_session.add(item)
    items.append(item)
  db_session.flush()
  ids = [item.id for item in items]
  offers = get_offers(db_session, [*reversed(ids), ids[0], -1], lock=True)
  assert list(offers) == sorted(ids)
  for item in items:
    offer = offers[item.id]
    assert offer.status == item.status and offer.title == item.title
    assert offer.available == (item.status == ProductStatus.PUBLISHED)
    assert offer.original_price == Decimal("1.01")
    assert offer.final_price == Decimal("0.51")
    assert get_offer(db_session, item.id) == offer
    assert get_owner_id(db_session, item.id) == uid
    with pytest.raises(ValidationError):
      offer.available = False
  assert get_offer(db_session, -1) is None
  assert get_offers(db_session, []) == {}
  with pytest.raises(NotFound):
    get_owner_id(db_session, -1)
  db_session.rollback()
  assert get_offers(db_session, ids) == {}
