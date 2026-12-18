from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import PublicProductRead
from app.modules.catalog.schemas.search import (
  CatalogQuery,
  RankedProductRead,
  SemanticQuery,
)
from app.modules.catalog.services.product import public_card, public_catalog
from app.modules.catalog.services.search import semantic_search
from app.modules.catalog.services.similar_products import similar_products

router = APIRouter(prefix="/products", tags=["Catalog"])


@router.get("", response_model=list[PublicProductRead])
def listing(db: DbSession, query: Annotated[CatalogQuery, Query()]):
  return public_catalog(db, query)


@router.get(
  "/search/semantic",
  response_model=list[RankedProductRead],
)
def search_by_meaning(
  db: DbSession,
  query: Annotated[SemanticQuery, Query()],
):
  return semantic_search(db, query)


@router.get("/{product_id:int}", response_model=PublicProductRead)
def details(product_id: int, db: DbSession):
  return public_card(db, product_id)


@router.get(
  "/{product_id:int}/similar",
  response_model=list[RankedProductRead],
)
def similar(
  product_id: int,
  db: DbSession,
  limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
  return similar_products(db, product_id, limit)
