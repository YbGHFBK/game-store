from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import change_owner
from app.modules.identity.contracts import active_account
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.services.audit import record
from app.modules.projects.services.authorization import require_owner


def transfer(db: Session, product_id: int, actor_id: int, new_owner_id: int) -> None:
  with transaction(db):
    # require_owner checks the latest owner after acquiring FOR UPDATE.
    require_owner(db, product_id, actor_id)
    if actor_id == new_owner_id:
      raise DomainError("Already the owner")
    repo = MembershipRepository(db)
    target = repo.get(product_id, new_owner_id)
    if target is None or not active_account(db, new_owner_id):
      raise NotFound("Active project member not found")
    # Ownership supersedes assignments. No dormant rights after a later transfer.
    target.roles.clear()
    target.grants.clear()
    change_owner(db, product_id, new_owner_id)
    record(db, product_id, actor_id, "ownership.transferred", new_owner_id)
