"""Check the same-origin browser entry point, module graph and cookie session."""

import re

from fastapi.testclient import TestClient

from app.main import app


def test_frontend_serves_only_public_modules():
  with TestClient(app) as browser:
    root = browser.get("/")
    assert root.status_code == 200
    assert "text/html" in root.headers["content-type"]
    assert 'type="module"' in root.text
    assert "/ui/app.js" in root.text
    assert "text/css" in browser.get("/ui/style.css").headers["content-type"]
    pending = {"app.js"}
    seen = set()
    while pending:
      name = pending.pop()
      seen.add(name)
      response = browser.get("/ui/" + name)
      assert response.status_code == 200
      assert response.headers["cache-control"] == "no-cache"
      assert "javascript" in response.headers["content-type"]
      pending.update(
        set(re.findall(r'["\']\./([a-z]+\.js)["\']', response.text)) - seen
      )
    assert {"core.js", "shop.js", "projects.js", "editor.js", "commerce.js"} <= seen
    shop = browser.get("/ui/shop.js")
    cached = browser.get("/ui/shop.js", headers={"If-None-Match": shop.headers["etag"]})
    assert cached.status_code == 304
    assert cached.headers["cache-control"] == "no-cache"
    for private in [
      "/ui/.env",
      "/ui/%2e%2e/.env",
      "/ui/.local/storage",
      "/ui/backend/app/main.py",
    ]:
      assert browser.get(private).status_code == 404


def test_storefront_reload_permissions_and_logout(client):
  origin = {"Origin": "http://testserver"}
  csrf = {**origin, "X-CSRF-Protection": "1"}
  credentials = {"username": "shop_user", "password": "test-password"}
  assert (
    client.post(
      "/api/v1/auth/register", json={**credentials, "email": "shop@example.com"}
    ).status_code
    == 201
  )
  assert (
    client.post("/api/v1/auth/login", headers=origin, json=credentials).status_code
    == 200
  )
  assert client.get("/").status_code == 200
  assert client.get("/api/v1/cart").status_code == 401
  assert client.post("/api/v1/auth/refresh", headers=origin).status_code == 403
  session = client.post("/api/v1/auth/refresh", headers=csrf)
  assert session.status_code == 200
  auth = {"Authorization": "Bearer " + session.json()["access_token"]}
  assert client.get("/api/v1/cart", headers=auth).status_code == 200
  assert (
    client.get("/api/v1/admin/moderation/products", headers=auth).status_code == 403
  )
  assert client.post("/api/v1/auth/logout", headers=csrf).status_code == 204
  assert client.post("/api/v1/auth/refresh", headers=csrf).status_code == 401
