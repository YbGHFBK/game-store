from hashlib import file_digest
from typing import BinaryIO

from sqlalchemy.orm import Session

from app.api.errors import DomainError, Forbidden, NotFound
from app.core.config import Settings
from app.db.transaction import transaction
from app.modules.catalog.contracts import (
  get_owner_id,
  require_build_review,
  withdraw_without_build,
)
from app.modules.distribution.contracts import has_active_build
from app.modules.distribution.models.product_file import ProductFile
from app.modules.distribution.repositories.build import BuildRepository
from app.modules.distribution.schemas.build import BuildRead
from app.modules.distribution.services.storage import resolve_key, store


def upload(
  db: Session,
  settings: Settings,
  product_id: int,
  stream: BinaryIO,
  version: str,
  platform: str,
) -> BuildRead:
  platform = platform.lower()
  # Keep cleanup active until the database commit has succeeded.
  with store(settings.storage_root, stream, settings.max_build_bytes) as (
    key,
    size,
    digest,
  ):
    with transaction(db):
      require_build_review(db, product_id)
      item = ProductFile(
        product_id=product_id,
        version=version,
        platform=platform,
        file_name=f"product-{product_id}-{platform}-{version}.zip",
        file_path=key,
        file_size=size,
        checksum_sha256=digest,
        is_active=False,
      )
      BuildRepository(db).save(item)
      return BuildRead.model_validate(item)


def versions(db: Session, product_id: int) -> list[ProductFile]:
  get_owner_id(db, product_id)
  return BuildRepository(db).versions(product_id, active_only=False)


def change_activation(
  db: Session,
  settings: Settings,
  file_id: int,
  active: bool,
  *,
  project_id: int | None = None,
) -> BuildRead:
  with transaction(db):
    repo = BuildRepository(db)
    pid = repo.get(file_id).product_id
    if project_id is not None:
      if project_id != pid:
        raise NotFound("File unavailable")
      if active:
        raise Forbidden("Administrator approval required")
    # Publication, uploads and activation all serialize on the same product.
    get_owner_id(db, pid, lock=True)
    item = repo.get(file_id, lock=True)
    if active:
      path = resolve_key(settings.storage_root, item.file_path)
      if not path.is_file():
        raise NotFound("File unavailable")
      with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != item.checksum_sha256:
          raise DomainError("Build checksum mismatch")
      item.is_active = True
    elif item.is_active:
      repo.deactivate(item)
      if not has_active_build(db, pid):
        withdraw_without_build(db, pid)
    return BuildRead.model_validate(item)


def inactive(db: Session, offset: int, limit: int) -> list[ProductFile]:
  return BuildRepository(db).inactive(offset, limit)
