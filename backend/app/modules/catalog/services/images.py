from pathlib import Path
from typing import BinaryIO

from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.db.transaction import transaction
from app.modules.catalog.models.product_image import ProductImage
from app.modules.catalog.repositories.images import add_image, delete_image, get_image
from app.modules.catalog.schemas.image import ImageRead, ImageType
from app.modules.catalog.services.image_storage import decode, image_path, store
from app.modules.catalog.services.product import get_product, public_product
from app.modules.catalog.types import ProductStatus


def prepare_change(db: Session, product_id: int) -> None:
  item = get_product(db, product_id, lock=True)
  if item.status == ProductStatus.ARCHIVED:
    raise DomainError("Cannot change archived product")
  if item.status in {ProductStatus.PUBLISHED, ProductStatus.PENDING_REVIEW}:
    item.status = ProductStatus.DRAFT
    item.moderation_reason = None


def upload(
  db: Session,
  root: Path,
  product_id: int,
  stream: BinaryIO,
  mime: str | None,
  kind: ImageType,
  order: int,
) -> ImageRead:
  content, extension = decode(stream, mime)
  path = None
  try:
    with transaction(db):
      prepare_change(db, product_id)
      path = store(root, content, extension)
      item = ProductImage(
        product_id=product_id, file_path=path.name, image_type=kind, sort_order=order
      )
      add_image(db, item)
      return ImageRead.model_validate(item)
  except Exception:
    if path:
      path.unlink(missing_ok=True)
    raise


def remove(
  db: Session, root: Path, image_id: int, product_id: int | None = None
) -> None:
  with transaction(db):
    item = get_image(db, image_id, product_id)
    prepare_change(db, item.product_id)
    path = image_path(root, item.file_path)
    delete_image(db, item)
  # Keep the original file if the database transaction failed.
  path.unlink(missing_ok=True)


def preview_image(db: Session, root: Path, product_id: int, image_id: int) -> Path:
  item = get_image(db, image_id, product_id)
  path = image_path(root, item.file_path)
  if not path.is_file():
    raise NotFound("Image not found")
  return path


def public_image(db: Session, root: Path, product_id: int, image_id: int) -> Path:
  product = public_product(db, product_id)
  for item in product.images:
    if item.id == image_id:
      path = image_path(root, item.file_path)
      if path.is_file():
        return path
  raise NotFound("Image not found")
