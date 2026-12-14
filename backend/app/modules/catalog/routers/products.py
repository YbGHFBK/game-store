from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import ProductRead
from app.modules.catalog.schemas.search import CatalogQuery
from app.modules.catalog.services.product import public_catalog, public_product

router = APIRouter(prefix="/products", tags=["Catalog"])


@router.get("", response_model=list[ProductRead])
def listing(db: DbSession, query: Annotated[CatalogQuery, Query()]):
  return public_catalog(db, query)


@router.get("/{product_id:int}", response_model=ProductRead)
def details(product_id: int, db: DbSession):
  return public_product(db, product_id)
