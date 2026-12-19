from typing import Annotated

from fastapi import APIRouter, Depends, Form, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.dependencies import DbSession, SettingsDep
from app.modules.catalog.schemas.image import ImageRead, ImageType
from app.modules.catalog.services import images
from app.modules.identity.dependencies import require_admin
from app.modules.projects.dependencies import require_project_permission
from app.modules.projects.types import PermissionCode

router = APIRouter(tags=["Product images"])
manage = Depends(require_project_permission(PermissionCode.MANAGE_IMAGES))


@router.post("/projects/{product_id}/images", dependencies=[manage], status_code=201)
@router.post(
  "/admin/products/{product_id}/images",
  dependencies=[Depends(require_admin)],
  status_code=201,
)
def upload(
  product_id: int,
  file: UploadFile,
  db: DbSession,
  settings: SettingsDep,
  image_type: Annotated[ImageType, Form()] = "screenshot",
  sort_order: Annotated[int, Form(ge=0, le=2147483647)] = 0,
) -> ImageRead:
  return images.upload(
    db,
    settings.storage_root,
    product_id,
    file.file,
    file.content_type,
    image_type,
    sort_order,
  )


@router.delete(
  "/projects/{product_id}/images/{image_id}", dependencies=[manage], status_code=204
)
def delete(
  product_id: int, image_id: int, db: DbSession, settings: SettingsDep
) -> Response:
  images.remove(db, settings.storage_root, image_id, product_id)
  return Response(status_code=204)


@router.delete(
  "/admin/images/{image_id}", dependencies=[Depends(require_admin)], status_code=204
)
def delete_admin(image_id: int, db: DbSession, settings: SettingsDep) -> Response:
  images.remove(db, settings.storage_root, image_id)
  return Response(status_code=204)


@router.get(
  "/projects/{product_id}/images/{image_id}",
  dependencies=[manage],
  response_class=FileResponse,
)
@router.get(
  "/admin/products/{product_id}/images/{image_id}",
  dependencies=[Depends(require_admin)],
  response_class=FileResponse,
)
def preview_image(product_id: int, image_id: int, db: DbSession, settings: SettingsDep):
  path = images.preview_image(db, settings.storage_root, product_id, image_id)
  return FileResponse(
    path,
    headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
  )


@router.get("/products/{product_id}/images/{image_id}", response_class=FileResponse)
def read_image(product_id: int, image_id: int, db: DbSession, settings: SettingsDep):
  path = images.public_image(db, settings.storage_root, product_id, image_id)
  return FileResponse(
    path, headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}
  )
