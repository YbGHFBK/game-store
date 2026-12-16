from typing import BinaryIO

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.transaction import transaction
from app.modules.catalog.contracts import require_build_review
from app.modules.distribution.models.product_file import ProductFile
from app.modules.distribution.repositories.build import BuildRepository
from app.modules.distribution.schemas.build import BuildRead
from app.modules.distribution.services.storage import store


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
