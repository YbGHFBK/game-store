from fastapi import APIRouter, Query, Response

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.wishlist import WishlistAdd, WishlistEntry
from app.modules.catalog.services import wishlist
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])


@router.get("")
def listing(
  db: DbSession,
  user: CurrentUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
) -> list[WishlistEntry]:
  return wishlist.listing(db, user.id, offset, limit)


@router.post("/items", status_code=201)
def add(data: WishlistAdd, db: DbSession, user: CurrentUser) -> WishlistEntry:
  return wishlist.add(db, user.id, data.product_id)


@router.delete("/items/{product_id}", status_code=204)
def remove(product_id: int, db: DbSession, user: CurrentUser) -> Response:
  wishlist.remove(db, user.id, product_id)
  return Response(status_code=204)
