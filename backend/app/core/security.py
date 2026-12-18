from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
  return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
  return _password_hasher.verify(password, password_hash)


ACCESS_TOKEN_ALGORITHM = "HS256"
ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)


class InvalidAccessTokenError(Exception):
  pass


def create_access_token(user_id: int, secret: str) -> str:
  now = datetime.now(UTC)
  payload = {
    "sub": str(user_id),
    "iat": now,
    "exp": now + ACCESS_TOKEN_LIFETIME,
  }
  return jwt.encode(payload, secret, algorithm=ACCESS_TOKEN_ALGORITHM)


def read_access_token(token: str, secret: str) -> int:
  if len(token) > 4096 or not token.isascii():
    raise InvalidAccessTokenError
  try:
    payload = jwt.decode(
      token,
      secret,
      algorithms=[ACCESS_TOKEN_ALGORITHM],
      options={"require": ["sub", "iat", "exp"]},
    )
  except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError) as exc:
    raise InvalidAccessTokenError from exc

  subject = payload["sub"]
  if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
    raise InvalidAccessTokenError

  if len(subject) > 10 or not 1 <= int(subject) <= 2_147_483_647:
    raise InvalidAccessTokenError

  return int(subject)
