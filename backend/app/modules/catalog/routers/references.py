from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import DbSession
from app.modules.catalog.models.reference import (
  Category,
  Developer,
  Publisher,
)
from app.modules.catalog.schemas.reference import (
  CategoryRead,
  CompanyRead,
)
from app.modules.catalog.services.reference import (
  ReferenceNotFoundError,
  ReferenceService,
)

router = APIRouter(tags=["Catalog references"])


class ReferenceQuery(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
  )

  search: str | None = Field(default=None, min_length=1, max_length=150)
  offset: int = Field(default=0, ge=0)
  limit: int = Field(default=50, ge=1, le=100)


ReferenceParams = Annotated[ReferenceQuery, Query()]


def get_reference(db, model, item_id):
  try:
    return ReferenceService(db, model).get_by_id(item_id)
  except ReferenceNotFoundError as exc:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail="Reference not found",
    ) from exc


@router.get("/categories", response_model=list[CategoryRead])
def get_categories(db: DbSession, params: ReferenceParams):
  return ReferenceService(db, Category).get_list(**params.model_dump())


@router.get("/categories/{item_id}", response_model=CategoryRead)
def get_category(item_id: int, db: DbSession):
  return get_reference(db, Category, item_id)


@router.get("/developers", response_model=list[CompanyRead])
def get_developers(db: DbSession, params: ReferenceParams):
  return ReferenceService(db, Developer).get_list(**params.model_dump())


@router.get("/developers/{item_id}", response_model=CompanyRead)
def get_developer(item_id: int, db: DbSession):
  return get_reference(db, Developer, item_id)


@router.get("/publishers", response_model=list[CompanyRead])
def get_publishers(db: DbSession, params: ReferenceParams):
  return ReferenceService(db, Publisher).get_list(**params.model_dump())


@router.get("/publishers/{item_id}", response_model=CompanyRead)
def get_publisher(item_id: int, db: DbSession):
  return get_reference(db, Publisher, item_id)
