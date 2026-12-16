from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.api.errors import DomainError, Forbidden, NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import read_project
from app.modules.identity.contracts import active_account
from app.modules.projects.models.invitation import Invitation
from app.modules.projects.repositories.invitation import InvitationRepository
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.schemas.invitation import InvitationCreate, InvitationRead
from app.modules.projects.services.audit import record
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
    record(
      db,
      product_id,
      actor_id,
      "invitation.created",
      target,
      invitation_id=item.id,
      roles=sorted(data.roles),
    )
    return snapshot(item)


def incoming(db: Session, user_id: int) -> list[InvitationRead]:
  return [snapshot(i) for i in InvitationRepository(db).listing(user_id=user_id)]


def outgoing(db: Session, product_id: int, user_id: int) -> list[InvitationRead]:
  require_owner(db, product_id, user_id)
  return [snapshot(i) for i in InvitationRepository(db).listing(product_id=product_id)]


def pending(
  db: Session, invitation_id: int, actor_id: int, *, revoke: bool = False
) -> Invitation:
  repo = InvitationRepository(db)
  product_id = repo.product_id(invitation_id)
  if product_id is None:
    raise NotFound("Invitation not found")
  # Always lock the product before the invitation, including during re-invitation.
  if revoke:
    require_owner(db, product_id, actor_id)
  else:
    read_project(db, product_id, lock=True)
  item = repo.lock(invitation_id)
  if item is None or item.product_id != product_id:
    raise NotFound("Invitation not found")
  if not revoke and item.invited_user_id != actor_id:
    raise Forbidden("Invitation belongs to another account")
  if item.status != "pending" or item.expires_at <= datetime.now(UTC):
    raise DomainError("Invitation is no longer pending")
  return item


def respond(
  db: Session, invitation_id: int, user_id: int, *, accept: bool
) -> InvitationRead:
  with transaction(db):
    item = pending(db, invitation_id, user_id)
    if accept:
      MembershipRepository(db).add(item.product_id, user_id, list(item.roles))
    item.status = "accepted" if accept else "declined"
    item.resolved_at = datetime.now(UTC)
    record(
      db,
      item.product_id,
      user_id,
      "invitation." + item.status,
      user_id,
      invitation_id=item.id,
      roles=[r.code for r in item.roles],
    )
    return snapshot(item)


def revoke(db: Session, invitation_id: int, user_id: int) -> None:
  with transaction(db):
    item = pending(db, invitation_id, user_id, revoke=True)
    record(
      db,
      item.product_id,
      user_id,
      "invitation.revoked",
      item.invited_user_id,
      invitation_id=item.id,
    )
    item.status = "revoked"
    item.resolved_at = datetime.now(UTC)
