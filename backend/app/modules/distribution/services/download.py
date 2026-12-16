from hashlib import file_digest
from pathlib import Path

from sqlalchemy.orm import Session

from app.api.errors import Forbidden, NotFound
from app.db.transaction import transaction
from app.modules.distribution.contracts import has_entitlement
from app.modules.distribution.models.product_file import ProductFile
from app.modules.distribution.repositories.build import BuildRepository
from app.modules.distribution.repositories.download import record_request
from app.modules.distribution.services.storage import resolve_key


def require_license(db: Session, user_id: int, product_id: int) -> None:
  if not has_entitlement(db, user_id, product_id):
    raise Forbidden("Product license required")


def available_files(
  db: Session, user_id: int, product_id: int, platform: str | None = None
) -> list[ProductFile]:
  require_license(db, user_id, product_id)
  return BuildRepository(db).versions(product_id, platform=platform)


def authorized_file(db: Session, user_id: int, file_id: int) -> ProductFile:
  item = BuildRepository(db).get(file_id)
  if not item.is_active:
    raise NotFound("File unavailable")
  require_license(db, user_id, item.product_id)
  return item


def requested_path(root: Path, item: ProductFile) -> Path:
  path = resolve_key(root, item.file_path)
  try:
    if path.is_file() and path.stat().st_size == item.file_size:
      with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() == item.checksum_sha256:
          return path
  except OSError as exc:
    raise NotFound("File unavailable") from exc
  raise NotFound("File unavailable")


def prepare_download(
  db: Session, root: Path, user_id: int, file_id: int
) -> tuple[Path, str]:
  with transaction(db):
    item = authorized_file(db, user_id, file_id)
    path = requested_path(root, item)
    record_request(db, user_id, item.id)
    return path, f"product-{item.product_id}-build-{item.id}.zip"
