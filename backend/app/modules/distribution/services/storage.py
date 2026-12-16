from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

CHUNK = 1024 * 1024


@contextmanager
def store(root: Path, stream: BinaryIO):
  """Keep the private file only when the caller's transaction succeeds."""
  key = uuid4().hex
  path = root / "builds" / key
  path.parent.mkdir(parents=True, exist_ok=True)
  output = path.open("xb")
  try:
    with output:
      while chunk := stream.read(CHUNK):
        output.write(chunk)
    yield key
  except BaseException:
    path.unlink(missing_ok=True)
    raise
