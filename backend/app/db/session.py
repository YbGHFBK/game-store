from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

database_url = get_settings().database_url.get_secret_value()

engine = create_engine(
  database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3}
)

SessionLocal = sessionmaker(bind=engine)


def get_db() -> Iterator[Session]:
  with SessionLocal() as session:
    yield session
