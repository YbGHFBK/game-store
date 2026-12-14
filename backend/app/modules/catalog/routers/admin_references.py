from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.dependencies import DbSession
from app.modules.catalog.models.reference import (
  Category,
  Developer,
  Publisher,
)
from app.modules.catalog.routers.references import (
  router as public_router,
)
from app.modules.catalog.schemas.reference import (
  CategoryRead,
  CategoryWrite,
  CompanyRead,
  CompanyWrite,
)
from app.modules.catalog.services.reference import (
  ReferenceAlreadyExistsError,
  ReferenceInUseError,
  ReferenceNotFoundError,
  ReferenceService,
)
from app.modules.identity.dependencies import require_admin

router = APIRouter(
  prefix="/admin",
  tags=["Admin references"],
  dependencies=[Depends(require_admin)],
)

router.include_router(public_router)


@contextmanager
def handle_reference_errors():
  try:
    yield
  except ReferenceNotFoundError as exc:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail="Reference not found",
    ) from exc
  except ReferenceAlreadyExistsError as exc:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail="Reference already exists",
    ) from exc
  except ReferenceInUseError as exc:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail="Reference is in use",
    ) from exc


@router.post(
  "/categories",
  response_model=CategoryRead,
  status_code=status.HTTP_201_CREATED,
)
def create_category(data: CategoryWrite, db: DbSession):
  with handle_reference_errors():
    return ReferenceService(db, Category).create(data)


@router.put(
  "/categories/{item_id}",
  response_model=CategoryRead,
)
def update_category(
  item_id: int,
  data: CategoryWrite,
  db: DbSession,
):
  with handle_reference_errors():
    return ReferenceService(db, Category).update(item_id, data)


@router.delete(
  "/categories/{item_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
def delete_category(item_id: int, db: DbSession) -> Response:
  with handle_reference_errors():
    ReferenceService(db, Category).delete(item_id)

  return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
  "/developers",
  response_model=CompanyRead,
  status_code=status.HTTP_201_CREATED,
)
def create_developer(data: CompanyWrite, db: DbSession):
  with handle_reference_errors():
    return ReferenceService(db, Developer).create(data)


@router.put(
  "/developers/{item_id}",
  response_model=CompanyRead,
)
def update_developer(
  item_id: int,
  data: CompanyWrite,
  db: DbSession,
):
  with handle_reference_errors():
    return ReferenceService(db, Developer).update(item_id, data)


@router.delete(
  "/developers/{item_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
def delete_developer(item_id: int, db: DbSession) -> Response:
  with handle_reference_errors():
    ReferenceService(db, Developer).delete(item_id)

  return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
  "/publishers",
  response_model=CompanyRead,
  status_code=status.HTTP_201_CREATED,
)
def create_publisher(data: CompanyWrite, db: DbSession):
  with handle_reference_errors():
    return ReferenceService(db, Publisher).create(data)


@router.put(
  "/publishers/{item_id}",
  response_model=CompanyRead,
)
def update_publisher(
  item_id: int,
  data: CompanyWrite,
  db: DbSession,
):
  with handle_reference_errors():
    return ReferenceService(db, Publisher).update(item_id, data)


@router.delete(
  "/publishers/{item_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
def delete_publisher(item_id: int, db: DbSession) -> Response:
  with handle_reference_errors():
    ReferenceService(db, Publisher).delete(item_id)

  return Response(status_code=status.HTTP_204_NO_CONTENT)
