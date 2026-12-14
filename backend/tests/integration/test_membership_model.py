import pytest
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError

from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.product import ProductCreate
from app.modules.projects.models.membership import member_permissions, member_roles
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.types import RoleCode


def test_membership_keys_and_presets(db_session, actor):
  uid, _ = actor("unique")
  product = ProductRepository(db_session).create(
    uid, ProductCreate(title="Test", slug="test", product_type="game")
  )
  repo = MembershipRepository(db_session)
  roles = repo.roles(set(RoleCode))
  assert {r.code: {p.code for p in r.permissions} for r in roles} == {
    "developer": {
      "edit_metadata",
      "manage_images",
      "edit_requirements",
      "upload_builds",
      "manage_versions",
    },
    "publisher": {
      "edit_metadata",
      "manage_images",
      "manage_prices",
      "manage_discounts",
      "submit_review",
      "view_sales",
    },
  }
  member = repo.add(product.id, uid, roles)
  assert repo.get(product.id, uid).roles == roles
  with pytest.raises(IntegrityError), db_session.begin_nested():
    repo.add(product.id, uid)
  with pytest.raises(IntegrityError), db_session.begin_nested():
    db_session.execute(
      insert(member_roles).values(member_id=member.id, role_id=roles[0].id)
    )
  grant = insert(member_permissions).values(
    member_id=member.id, permission_id=roles[0].permissions[0].id
  )
  db_session.execute(grant)
  with pytest.raises(IntegrityError), db_session.begin_nested():
    db_session.execute(grant)
