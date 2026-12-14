from sqlalchemy.orm import Session

from app.db.transaction import transaction
from app.modules.catalog import contracts as catalog
from app.modules.catalog.schemas.product import ProductCreate, ProjectRead
from app.modules.projects.repositories.membership import MembershipRepository


def create_project(db: Session, user_id: int, data: ProductCreate) -> ProjectRead:
  with transaction(db):
    draft = catalog.create_draft(db, user_id, data)
    MembershipRepository(db).add(draft.id, user_id)
  return draft
