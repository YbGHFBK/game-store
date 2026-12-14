from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.db.transaction import transaction
from app.modules.identity.contracts import active_account
from app.modules.projects.models.invitation import Invitation
from app.modules.projects.repositories.invitation import InvitationRepository
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.schemas.invitation import InvitationCreate, InvitationRead
from app.modules.projects.services.authorization import require_owner

INVITATION_LIFETIME = timedelta(days=7)


def snapshot(item: Invitation) -> InvitationRead:
  expired = item.status == "pending" and item.expires_at <= datetime.now(UTC)
  return InvitationRead(
    id=item.id,
    product_id=item.product_id,
    invited_user_id=item.invited_user_id,
    invited_by=item.invited_by,
    roles=[r.code for r in item.roles],
    status="expired" if expired else item.status,
    expires_at=item.expires_at,
    created_at=item.created_at,
    resolved_at=item.expires_at if expired else item.resolved_at,
  )


def invite(
  db: Session, product_id: int, actor_id: int, data: InvitationCreate
) -> InvitationRead:
  with transaction(db):
    require_owner(db, product_id, actor_id)
    target = data.invited_user_id
    if not active_account(db, target):
      raise NotFound("Active account not found")
    members = MembershipRepository(db)
    if members.get(product_id, target):
      raise DomainError("Already a member")
    now = datetime.now(UTC)
    invitations = InvitationRepository(db)
    invitations.expire_pending(product_id, target, now)
    item = Invitation(
      product_id=product_id,
      invited_user_id=target,
      invited_by=actor_id,
      expires_at=now + INVITATION_LIFETIME,
      roles=members.roles(data.roles),
    )
    invitations.add(item)
    return snapshot(item)


def incoming(db: Session, user_id: int) -> list[InvitationRead]:
  return [snapshot(i) for i in InvitationRepository(db).listing(user_id=user_id)]


def outgoing(db: Session, product_id: int, user_id: int) -> list[InvitationRead]:
  require_owner(db, product_id, user_id)
  return [snapshot(i) for i in InvitationRepository(db).listing(product_id=product_id)]
