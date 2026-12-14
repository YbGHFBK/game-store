import re
from pathlib import Path
from uuid import uuid4

from app.api.errors import NotFound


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
