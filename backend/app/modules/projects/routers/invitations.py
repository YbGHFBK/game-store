from fastapi import APIRouter, Response

from app.api.dependencies import DbSession
from app.modules.identity.dependencies import CurrentUser
from app.modules.projects.schemas.invitation import InvitationCreate, InvitationRead
from app.modules.projects.services import invitations

router = APIRouter(tags=["Invitations"])


@router.post("/projects/{product_id}/invitations", status_code=201)
def invite(
  product_id: int, data: InvitationCreate, db: DbSession, user: CurrentUser
) -> InvitationRead:
  return invitations.invite(db, product_id, user.id, data)


@router.get("/projects/{product_id}/invitations")
def outgoing(product_id: int, db: DbSession, user: CurrentUser) -> list[InvitationRead]:
  return invitations.outgoing(db, product_id, user.id)


@router.get("/invitations")
def incoming(db: DbSession, user: CurrentUser) -> list[InvitationRead]:
  return invitations.incoming(db, user.id)


@router.post("/invitations/{invitation_id}/accept")
def accept(invitation_id: int, db: DbSession, user: CurrentUser) -> InvitationRead:
  return invitations.respond(db, invitation_id, user.id, accept=True)


@router.post("/invitations/{invitation_id}/decline")
def decline(invitation_id: int, db: DbSession, user: CurrentUser) -> InvitationRead:
  return invitations.respond(db, invitation_id, user.id, accept=False)


@router.delete("/invitations/{invitation_id}", status_code=204)
def revoke(invitation_id: int, db: DbSession, user: CurrentUser) -> Response:
  invitations.revoke(db, invitation_id, user.id)
  return Response(status_code=204)
