from getpass import getpass

from pydantic import ValidationError

from app.db.session import SessionLocal
from app.modules.identity.schemas.user import UserCreate
from app.modules.identity.services.admin import create_admin
from app.modules.identity.services.auth import UserAlreadyExistsError


def main() -> None:
  username = input("Username: ")
  email = input("Email: ")

  password = getpass("Password: ")
  confirmation = getpass("Confirm password: ")

  if password != confirmation:
    raise SystemExit("Passwords do not match")

  try:
    data = UserCreate(
      username=username,
      email=email,
      password=password,
    )
  except ValidationError:
    raise SystemExit("Invalid username, email or password") from None

  try:
    with SessionLocal() as session:
      create_admin(session, data)

  except UserAlreadyExistsError:
    raise SystemExit("Username or email is already in use") from None

  print("Administrator created successfully")


if __name__ == "__main__":
  main()
