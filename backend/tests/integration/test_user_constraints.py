import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.identity.repositories.user import UserRepository


@pytest.mark.parametrize(
  ("username", "email"),
  [
    ("player", "other@example.com"),
    ("other", "player@example.com"),
  ],
)
def test_user_rejects_duplicate_username_or_email(
  db_session: Session,
  username: str,
  email: str,
) -> None:
  repository = UserRepository(db_session)
  repository.create(
    username="player",
    email="player@example.com",
    password_hash="test-hash",
  )

  with pytest.raises(IntegrityError) as error:
    repository.create(username=username, email=email, password_hash="test-hash")

  assert error.value.orig.sqlstate == "23505"


def test_database_rejects_invalid_user_role(db_session: Session) -> None:
  with pytest.raises(IntegrityError) as error:
    db_session.execute(
      text("""
        INSERT INTO identity.users (username, email, password_hash, role)
        VALUES (:username, :email, :password_hash, :role)
      """),
      {
        "username": "player",
        "email": "player@example.com",
        "password_hash": "test-hash",
        "role": "guest",
      },
    )

  assert error.value.orig.sqlstate == "23514"
  assert error.value.orig.diag.constraint_name == "ck_users_role"


@pytest.mark.parametrize(
  "missing_field",
  ["username", "email", "password_hash", "role", "is_active"],
)
def test_database_rejects_null_required_user_field(
  db_session: Session,
  missing_field: str,
) -> None:
  values = {
    "username": "player",
    "email": "player@example.com",
    "password_hash": "test-hash",
    "role": "user",
    "is_active": True,
  }
  values[missing_field] = None

  with pytest.raises(IntegrityError) as error:
    db_session.execute(
      text("""
        INSERT INTO identity.users (username, email, password_hash, role, is_active)
        VALUES (:username, :email, :password_hash, :role, :is_active)
      """),
      values,
    )

  assert error.value.orig.sqlstate == "23502"
  assert error.value.orig.diag.column_name == missing_field
