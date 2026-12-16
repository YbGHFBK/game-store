from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.distribution.contracts import has_entitlement
from app.modules.distribution.schemas.library import LibraryEntry, Ownership
from app.modules.distribution.services.library import library
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/library", tags=["Library"])


@router.get("")
def list_library(
  db: DbSession,
  user: CurrentUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
) -> list[LibraryEntry]:
  return library(db, user.id, offset, limit)


@router.get("/{product_id}")
def check(product_id: int, db: DbSession, user: CurrentUser) -> Ownership:
  return Ownership(
    product_id=product_id, owned=has_entitlement(db, user.id, product_id)
  )
