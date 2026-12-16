from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.dependencies import DbSession, SettingsDep
from app.modules.distribution.schemas.build import BuildRead
from app.modules.distribution.services.download import available_files, prepare_download
from app.modules.identity.dependencies import CurrentUser

router = APIRouter(tags=["Downloads"])


@router.get("/library/{product_id}/files", response_model=list[BuildRead])
def versions(
  product_id: int,
  db: DbSession,
  user: CurrentUser,
  platform: str | None = Query(None, min_length=1, max_length=64),
):
  return available_files(db, user.id, product_id, platform)


@router.get(
  "/downloads/{file_id}",
  response_class=FileResponse,
  responses={200: {"content": {"application/zip": {}}}},
)
def download(file_id: int, db: DbSession, settings: SettingsDep, user: CurrentUser):
  path, name = prepare_download(db, settings.storage_root, user.id, file_id)
  return FileResponse(
    path,
    filename=name,
    media_type="application/zip",
    headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
  )
