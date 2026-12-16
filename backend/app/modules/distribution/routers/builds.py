from typing import Annotated

from fastapi import APIRouter, Form, UploadFile

from app.api.dependencies import DbSession, SettingsDep
from app.modules.distribution.schemas.build import BuildRead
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
