from fastapi import APIRouter, Response

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.cart import CartAdd, CartRead
from app.modules.commerce.services import cart
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get("")
def show(db: DbSession, user: CurrentUser) -> CartRead:
  return cart.read(db, user.id)


@router.post("/items", status_code=201)
def add(data: CartAdd, db: DbSession, user: CurrentUser) -> CartRead:
  cart.add(db, user.id, data.product_id)
  return cart.read(db, user.id)


@router.delete("/items/{product_id}", status_code=204)
def remove(product_id: int, db: DbSession, user: CurrentUser) -> Response:
  cart.remove(db, user.id, product_id)
  return Response(status_code=204)


@router.delete("", status_code=204)
def clear(db: DbSession, user: CurrentUser) -> Response:
  cart.remove(db, user.id)
  return Response(status_code=204)
