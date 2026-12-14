import re
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from PIL import Image, ImageOps

from app.api.errors import DomainError, NotFound


def image_path(root: Path, name: str) -> Path:
  if not re.fullmatch(r"[a-f0-9]{32}\.(jpg|png)", name):
    raise NotFound("Image not found")
  path = root / "images" / name
  if path.is_symlink() or path.parent.is_symlink():
    raise NotFound("Image not found")
  return path


def store(root: Path, content: bytes, extension: str) -> Path:
  path = image_path(root, f"{uuid4().hex}.{extension}")
  path.parent.mkdir(parents=True, exist_ok=True)
  with path.open("xb") as file:
    try:
      file.write(content)
    except OSError:
      file.close()
      path.unlink(missing_ok=True)
      raise
  return path


MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000


class TooLarge(DomainError):
  status = 413


class InvalidImage(DomainError):
  status = 415


def decode(stream: BinaryIO, mime: str | None) -> tuple[bytes, str]:
  raw = stream.read(MAX_BYTES + 1)
  if len(raw) > MAX_BYTES:
    raise TooLarge("Image exceeds 5 MiB")
  allowed = {"image/png": "PNG", "image/jpeg": "JPEG"}
  if mime not in allowed:
    raise InvalidImage("JPEG or PNG required")
  fmt = allowed[mime]
  try:
    with Image.open(BytesIO(raw), formats=[fmt]) as probe:
      if probe.width * probe.height > MAX_PIXELS:
        raise TooLarge("Image exceeds pixel limit")
      probe.verify()
    with Image.open(BytesIO(raw), formats=[fmt]) as source:
      if getattr(source, "is_animated", False):
        raise InvalidImage("Static image required")
      source.load()
      clean = ImageOps.exif_transpose(source).convert(
        "RGB" if fmt == "JPEG" else "RGBA"
      )
      clean.info.clear()
      output = BytesIO()
      clean.save(output, format=fmt)
  except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
    raise InvalidImage("Invalid image data") from exc
  if output.tell() > MAX_BYTES:
    raise TooLarge("Encoded image exceeds 5 MiB")
  return output.getvalue(), "jpg" if fmt == "JPEG" else "png"
