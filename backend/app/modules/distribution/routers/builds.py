from typing import Annotated

from fastapi import APIRouter, Form, Query, UploadFile

from app.api.dependencies import DbSession, SettingsDep
from app.modules.distribution.schemas.build import Activation, BuildRead
from app.modules.distribution.services import build
from app.modules.identity.dependencies import AdminUser, CurrentUser
from app.modules.projects.contracts import require_build_access

router = APIRouter(tags=["Product files"])
Label = Annotated[
  str, Form(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._+-]*$")
]


@router.post("/projects/{product_id}/files", status_code=201)
def upload(
  product_id: int,
  file: UploadFile,
  version: Label,
  platform: Label,
  db: DbSession,
  settings: SettingsDep,
  user: CurrentUser,
) -> BuildRead:
  require_build_access(db, product_id, user.id)
  return build.upload(db, settings, product_id, file.file, version, platform)


@router.post("/admin/products/{product_id}/files", status_code=201)
def admin_upload(
  product_id: int,
  file: UploadFile,
  version: Label,
  platform: Label,
  db: DbSession,
  settings: SettingsDep,
  user: AdminUser,
) -> BuildRead:
  return build.upload(db, settings, product_id, file.file, version, platform)


@router.get("/admin/products/{product_id}/files", response_model=list[BuildRead])
def admin_versions(product_id: int, db: DbSession, user: AdminUser):
  return build.versions(db, product_id)


@router.get("/projects/{product_id}/files", response_model=list[BuildRead])
def project_versions(product_id: int, db: DbSession, user: CurrentUser):
  require_build_access(db, product_id, user.id, manage=True)
  return build.versions(db, product_id)


@router.patch("/admin/files/{file_id}")
def approve(
  file_id: int, data: Activation, db: DbSession, settings: SettingsDep, user: AdminUser
) -> BuildRead:
  return build.change_activation(db, settings, file_id, data.is_active)


@router.patch("/projects/{product_id}/files/{file_id}")
def withdraw(
  product_id: int,
  file_id: int,
  data: Activation,
  db: DbSession,
  settings: SettingsDep,
  user: CurrentUser,
) -> BuildRead:
  require_build_access(db, product_id, user.id, manage=True)
  return build.change_activation(
    db, settings, file_id, data.is_active, project_id=product_id
  )


@router.get("/admin/moderation/files", response_model=list[BuildRead])
def inactive(
  db: DbSession,
  user: AdminUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return build.inactive(db, offset, limit)
