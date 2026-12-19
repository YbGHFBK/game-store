"""Build and smoke-test an isolated Compose project. Run from the repository root."""

import json
import os
import secrets
import subprocess
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZipFile


def main():
  project = "storecheck" + secrets.token_hex(8)
  env = dict(
    os.environ,
    POSTGRES_DB="demo",
    POSTGRES_USER="demo",
    POSTGRES_PASSWORD=secrets.token_urlsafe(),
    JWT_SECRET=secrets.token_urlsafe(),
    DEMO_PASSWORD=secrets.token_urlsafe(),
    ENVIRONMENT="test",
    DB_PORT="0",
    APP_PORT="0",
  )

  def compose(*args, capture=False):
    return subprocess.run(
      ["docker", "compose", "-f", "docker-compose.yml", "-p", project, *args],
      env=env,
      check=True,
      stdout=subprocess.PIPE if capture else None,
      text=True,
    ).stdout

  def run(*cmd):
    compose("run", "--rm", "-T", "app", *cmd)

  compose("build", "app")
  try:
    compose("up", "-d", "--wait", "db")
    run("alembic", "upgrade", "head")
    cache = Path(".local/models").resolve()
    if list(cache.glob("models--*/snapshots/*/model.safetensors")):
      compose(
        "run",
        "--rm",
        "-T",
        "-v",
        f"{cache}:/cache:ro",
        "app",
        "python",
        "-c",
        "import shutil; shutil.copytree('/cache','/models',dirs_exist_ok=True,copy_function=shutil.copyfile)",
      )
    else:
      run("python", "-m", "scripts.download_embedding_model")
    for _ in range(2):
      compose(
        "run",
        "--rm",
        "-T",
        "-e",
        "DEMO_PASSWORD",
        "app",
        "python",
        "-m",
        "scripts.seed",
      )
    run("python", "-m", "scripts.refresh_embeddings")
    compose("up", "-d", "--wait", "app")
    compose("down")
    compose("up", "-d", "--wait")
    base = "http://" + compose("port", "app", "8000", capture=True).strip()
    headers = {"Content-Type": "application/json"}

    def fetch(path, data=None, raw=False):
      req = Request(
        base + path, data=json.dumps(data).encode() if data else None, headers=headers
      )
      with urlopen(req, timeout=120) as response:
        return response.read() if raw else json.load(response)

    assert b"Game Store" in fetch("/", raw=True)
    assert fetch("/ui/app.js", raw=True)
    api = "/api/v1"
    products = fetch(api + "/products")
    assert len(products) == 6 and sum(p["review_count"] for p in products) == 2
    assert fetch(products[0]["images"][0]["url"], raw=True).startswith(b"\x89PNG")
    assert (
      len(
        fetch(
          api + "/products/search/semantic?" + urlencode({"q": "город", "limit": 6})
        )
      )
      == 6
    )
    login = fetch(
      api + "/auth/login", {"username": "demo_buyer", "password": env["DEMO_PASSWORD"]}
    )
    headers["Authorization"] = "Bearer " + login["access_token"]
    assert len(fetch(api + "/wishlist")) == 2
    library = fetch(api + "/library")
    assert len(library) == 2
    for item in library:
      files = fetch(f"{api}/library/{item['product_id']}/files")
      assert len(files) == 1
      with ZipFile(
        BytesIO(fetch(f"{api}/downloads/{files[0]['id']}", raw=True))
      ) as archive:
        assert archive.namelist() == ["README.txt"] and archive.testzip() is None
    print("Clean startup and persistent data verified.")
  finally:
    compose("down", "--volumes", "--rmi", "local")


if __name__ == "__main__":
  main()
