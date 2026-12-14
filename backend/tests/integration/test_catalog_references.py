import pytest

from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole

API = "/api/v1"
ADMIN = f"{API}/admin"

REFERENCES = [
  (
    "categories",
    {
      "name": "Open World",
      "slug": "open-world",
      "description": "Open world games",
    },
  ),
  (
    "developers",
    {
      "name": "Example Developer",
      "website": "https://developer.example.com/",
    },
  ),
  (
    "publishers",
    {
      "name": "Example Publisher",
      "website": "https://publisher.example.com/",
    },
  ),
]


def create_account(client, db_session, role):
  username = f"catalog-{role.value}"
  password = "example-test-password"

  response = client.post(
    f"{API}/auth/register",
    json={
      "username": username,
      "email": f"{username}@example.com",
      "password": password,
    },
  )

  assert response.status_code == 201

  user = db_session.get(User, response.json()["id"])
  assert user is not None

  user.role = role
  db_session.commit()

  response = client.post(
    f"{API}/auth/login",
    json={
      "username": username,
      "password": password,
    },
  )

  assert response.status_code == 200

  token = response.json()["access_token"]

  return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client, db_session):
  return create_account(client, db_session, UserRole.ADMIN)


@pytest.fixture
def user_headers(client, db_session):
  return create_account(client, db_session, UserRole.USER)


@pytest.mark.parametrize(("resource", "payload"), REFERENCES)
def test_reference_crud(
  client,
  admin_headers,
  resource,
  payload,
):
  admin_url = f"{ADMIN}/{resource}"
  public_url = f"{API}/{resource}"

  response = client.post(
    admin_url,
    headers=admin_headers,
    json=payload,
  )

  assert response.status_code == 201

  item = response.json()
  item_id = item["id"]

  assert item["name"] == payload["name"]

  response = client.get(f"{public_url}/{item_id}")

  assert response.status_code == 200
  assert response.json() == item

  response = client.get(public_url)

  assert response.status_code == 200
  assert item in response.json()

  updated_payload = {
    **payload,
    "name": "Updated reference",
  }

  response = client.put(
    f"{admin_url}/{item_id}",
    headers=admin_headers,
    json=updated_payload,
  )

  assert response.status_code == 200
  assert response.json()["name"] == "Updated reference"

  response = client.get(f"{public_url}/{item_id}")

  assert response.json()["name"] == "Updated reference"

  response = client.delete(
    f"{admin_url}/{item_id}",
    headers=admin_headers,
  )

  assert response.status_code == 204
  assert response.content == b""

  response = client.get(f"{public_url}/{item_id}")

  assert response.status_code == 404


@pytest.mark.parametrize(("resource", "payload"), REFERENCES)
def test_duplicate_reference(
  client,
  admin_headers,
  resource,
  payload,
):
  url = f"{ADMIN}/{resource}"

  response = client.post(
    url,
    headers=admin_headers,
    json=payload,
  )

  assert response.status_code == 201

  response = client.post(
    url,
    headers=admin_headers,
    json=payload,
  )

  assert response.status_code == 409
  assert response.json()["detail"] == "Reference already exists"

  response = client.get(f"{API}/{resource}")

  assert response.status_code == 200


def test_duplicate_category_slug(client, admin_headers):
  url = f"{ADMIN}/categories"

  response = client.post(
    url,
    headers=admin_headers,
    json={
      "name": "Role Playing",
      "slug": "rpg",
    },
  )

  assert response.status_code == 201

  response = client.post(
    url,
    headers=admin_headers,
    json={
      "name": "Another category",
      "slug": "rpg",
    },
  )

  assert response.status_code == 409


@pytest.mark.parametrize(("resource", "payload"), REFERENCES)
def test_guest_can_read_references(client, resource, payload):
  response = client.get(f"{API}/{resource}")

  assert response.status_code == 200
  assert isinstance(response.json(), list)


@pytest.mark.parametrize(("resource", "payload"), REFERENCES)
def test_reference_admin_permissions(
  client,
  user_headers,
  resource,
  payload,
):
  url = f"{ADMIN}/{resource}"

  requests = [
    ("GET", url, None),
    ("GET", f"{url}/1", None),
    ("POST", url, payload),
    ("PUT", f"{url}/1", payload),
    ("DELETE", f"{url}/1", None),
  ]

  for method, path, body in requests:
    response = client.request(
      method,
      path,
      json=body,
    )

    assert response.status_code == 401

    response = client.request(
      method,
      path,
      headers=user_headers,
      json=body,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(("resource", "payload"), REFERENCES)
def test_missing_reference(
  client,
  admin_headers,
  resource,
  payload,
):
  missing_id = 999999999

  public_url = f"{API}/{resource}/{missing_id}"
  admin_url = f"{ADMIN}/{resource}/{missing_id}"

  response = client.get(public_url)

  assert response.status_code == 404

  response = client.put(
    admin_url,
    headers=admin_headers,
    json=payload,
  )

  assert response.status_code == 404

  response = client.delete(
    admin_url,
    headers=admin_headers,
  )

  assert response.status_code == 404


@pytest.mark.parametrize(
  "slug",
  [
    "Open World",
    "UPPERCASE",
    "-rpg",
    "rpg-",
    "open--world",
    "",
  ],
)
def test_invalid_category_slug(
  client,
  admin_headers,
  slug,
):
  response = client.post(
    f"{ADMIN}/categories",
    headers=admin_headers,
    json={
      "name": "Example",
      "slug": slug,
    },
  )

  assert response.status_code == 422


def test_reference_rejects_extra_fields(client, admin_headers):
  response = client.post(
    f"{ADMIN}/developers",
    headers=admin_headers,
    json={
      "id": 123,
      "name": "Developer",
    },
  )

  assert response.status_code == 422


def test_invalid_company_website(client, admin_headers):
  response = client.post(
    f"{ADMIN}/publishers",
    headers=admin_headers,
    json={
      "name": "Publisher",
      "website": "not-a-url",
    },
  )

  assert response.status_code == 422


def test_reference_search_and_pagination(client, admin_headers):
  for name in ("Alpha Studio", "Beta Studio", "Gamma Games"):
    response = client.post(
      f"{ADMIN}/developers",
      headers=admin_headers,
      json={"name": name},
    )

    assert response.status_code == 201

  response = client.get(
    f"{API}/developers",
    params={"search": "STUDIO"},
  )

  assert response.status_code == 200

  names = [item["name"] for item in response.json()]

  assert names == ["Alpha Studio", "Beta Studio"]

  response = client.get(
    f"{API}/developers",
    params={
      "search": "studio",
      "offset": 1,
      "limit": 1,
    },
  )

  assert response.status_code == 200

  items = response.json()

  assert len(items) == 1
  assert items[0]["name"] == "Beta Studio"


@pytest.mark.parametrize(
  "params",
  [
    {"limit": 0},
    {"limit": 101},
    {"offset": -1},
  ],
)
def test_invalid_reference_pagination(client, params):
  response = client.get(
    f"{API}/categories",
    params=params,
  )

  assert response.status_code == 422
