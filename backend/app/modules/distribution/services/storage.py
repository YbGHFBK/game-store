import re
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4
from zipfile import is_zipfile

from app.api.errors import DomainError, NotFound

CHUNK = 1024 * 1024


class TooLarge(DomainError):
  status = 413


class InvalidArchive(DomainError):
  status = 415


def resolve_key(root: Path, key: str) -> Path:
  if not re.fullmatch(r"[a-f0-9]{32}", key):
    raise NotFound("File unavailable")
  root = root.resolve()
  folder = root / "builds"
  path = folder / key
  if (
    folder.is_symlink()
    or folder.is_junction()
    or path.is_symlink()
    or path.resolve().parent != folder
  ):
    raise NotFound("File unavailable")
  return path


@contextmanager
def store(root: Path, stream: BinaryIO, limit: int):
  """Keep the private file only when the caller's transaction succeeds."""
  key = uuid4().hex
  path = resolve_key(root, key)
  path.parent.mkdir(parents=True, exist_ok=True)
  output = path.open("xb")
  try:
    digest = sha256()
    size = 0
    with output:
      while chunk := stream.read(min(CHUNK, limit - size + 1)):
        size += len(chunk)
        if size > limit:
          raise TooLarge("Build exceeds size limit")
        output.write(chunk)
        digest.update(chunk)
    if not size or not is_zipfile(path):
      raise InvalidArchive("ZIP archive required")
    yield key, size, digest.hexdigest()
  except BaseException:
    path.unlink(missing_ok=True)
    raise
