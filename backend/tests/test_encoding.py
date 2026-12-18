import numpy as np
import pytest

from app.modules.catalog.services import encoding


def test_product_text():
  result = encoding.product_text(
    "  City Builder  ",
    "  Build a city  ",
  )

  assert result == "City Builder\nBuild a city"


def test_text_hash():
  first = encoding.text_hash("Build a city")
  second = encoding.text_hash("Build a city")
  changed = encoding.text_hash("Build a large city")

  assert len(first) == 64
  assert first == second
  assert first != changed


def test_normalization():
  vector = np.zeros(384, dtype=np.float32)

  vector[0] = 3
  vector[1] = 4

  result = encoding.normalize_vector(vector)

  assert np.isclose(result[0], 0.6)
  assert np.isclose(result[1], 0.8)
  assert np.isclose(np.linalg.norm(result), 1.0)


@pytest.mark.parametrize(
  "vector",
  [
    np.zeros(384),
    np.ones(383),
    np.ones(385),
    np.ones((1, 384)),
    np.full(384, np.nan),
    np.full(384, np.inf),
    np.full(384, -np.inf),
  ],
)
def test_invalid_vectors(vector):
  with pytest.raises(encoding.EmbeddingUnavailable):
    encoding.normalize_vector(vector)


@pytest.mark.parametrize("text", ["", " ", "\n", "\t"])
def test_empty_text(text):
  with pytest.raises(ValueError):
    encoding.encode_query(text)


def test_encode_product(fake_embedding_model):
  result = encoding.encode_product(
    "City Builder",
    "Build a city",
  )

  assert isinstance(result, list)
  assert len(result) == 384
  assert np.isclose(np.linalg.norm(result), 1.0)
  assert fake_embedding_model.calls == [["City Builder\nBuild a city"]]


def test_encode_query():
  vector = encoding.encode_query("Racing game")

  assert len(vector) == 384
  assert vector[0] == 0.0
  assert vector[1] == 1.0


def test_long_text(fake_embedding_model):
  text = "city " * 400

  result = encoding.encode_query(text)

  chunks = fake_embedding_model.calls[0]

  assert len(chunks) > 1

  assert all(
    len(fake_embedding_model.tokenizer.encode(chunk)) <= 128 for chunk in chunks
  )

  assert " ".join(chunks).split() == text.split()
  assert len(result) == 384
  assert np.isclose(np.linalg.norm(result), 1.0)


def test_chunk_average(fake_embedding_model):
  fake_embedding_model.max_seq_length = 3

  result = encoding.encode_query("city racing")

  expected = 1 / np.sqrt(2)

  assert np.isclose(result[0], expected)
  assert np.isclose(result[1], expected)
  assert np.isclose(np.linalg.norm(result), 1.0)
