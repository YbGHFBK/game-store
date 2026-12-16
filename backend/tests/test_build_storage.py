from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest

from app.api.errors import NotFound
from app.modules.distribution.services.storage import (
  CHUNK,
  InvalidArchive,
  TooLarge,
  resolve_key,
  store,
)


def archive():
  stream = BytesIO()
  with ZipFile(stream, "w") as z:
    z.writestr("demo.txt", b"x" * (CHUNK + 2))
  return stream.getvalue()


def test_stream(tmp_path):
  raw = archive()
  with store(tmp_path, BytesIO(raw), len(raw)) as (key, size, digest):
    assert size == len(raw) and digest == sha256(raw).hexdigest()
  assert resolve_key(tmp_path, key).read_bytes() == raw


def test_cleanup(tmp_path):
  raw = archive()
  for content, error in [
    (raw, TooLarge),
    (b"", InvalidArchive),
    (b"invalid", InvalidArchive),
  ]:
    with pytest.raises(error), store(tmp_path, BytesIO(content), len(raw) - 1):
      pytest.fail()
  with pytest.raises(RuntimeError), store(tmp_path, BytesIO(raw), len(raw)):
    raise RuntimeError("Rollback")
  assert not list((tmp_path / "builds").iterdir())


@pytest.mark.parametrize(
  "key", ["../other", "/tmp/file", "C:/other", r"..\other", "a" * 33]
)
def test_bad_keys(tmp_path, key):
  with pytest.raises(NotFound):
    resolve_key(tmp_path, key)


def test_link(tmp_path):
  folder = tmp_path / "builds"
  folder.mkdir()
  key = "a" * 32
  try:
    (folder / key).symlink_to(tmp_path / "outside")
  except OSError:
    pytest.skip("Symlinks not available")
  with pytest.raises(NotFound):
    resolve_key(tmp_path, key)
