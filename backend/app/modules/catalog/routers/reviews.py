from fastapi import APIRouter, Query, Response

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.review import (
  ReviewCreate,
  ReviewEdit,
  ReviewRead,
  Visibility,
)
from app.modules.catalog.services import review
from app.modules.identity.dependencies import AdminUser, CurrentUser

router = APIRouter(tags=["Reviews"])


@router.get("/products/{product_id}/reviews", response_model=list[ReviewRead])
def listing(
  product_id: int,
  db: DbSession,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return review.listing(db, product_id, offset, limit)


@router.post(
  "/products/{product_id}/reviews", response_model=ReviewRead, status_code=201
)
def create(product_id: int, data: ReviewCreate, db: DbSession, user: CurrentUser):
  return review.create(db, user.id, product_id, data)


@router.patch("/reviews/{review_id}", response_model=ReviewRead)
def edit(review_id: int, data: ReviewEdit, db: DbSession, user: CurrentUser):
  return review.edit(db, user.id, review_id, data)


@router.delete("/reviews/{review_id}", status_code=204)
def remove(review_id: int, db: DbSession, user: CurrentUser) -> Response:
  review.remove(db, user.id, review_id)
  return Response(status_code=204)


@router.patch("/admin/reviews/{review_id}", response_model=ReviewRead)
def moderate(review_id: int, data: Visibility, db: DbSession, user: AdminUser):
  return review.moderate(db, review_id, data.is_visible)


@router.get("/admin/reviews", response_model=list[ReviewRead])
def admin_reviews(
  db: DbSession,
  user: AdminUser,
  is_visible: bool | None = None,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return review.admin_page(db, is_visible, offset, limit)
