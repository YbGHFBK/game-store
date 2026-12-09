import os
from collections.abc import Iterator

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session, sessionmaker


database_url = URL.create(
  drivername="postgresql+psycopg",
  username=os.environ["POSTGRES_USER"],
  password=os.environ["POSTGRES_PASSWORD"],
  host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
  port=int(os.getenv("POSTGRES_PORT", "5432")),
  database=os.environ["POSTGRES_DB"],
)

engine = create_engine(
  database_url,
  pool_pre_ping=True,
  connect_args={"connect_timeout": 3}
)

SessionLocal = sessionmaker(bind=engine)

def get_db() -> Iterator[Session]:
  with SessionLocal() as session:
    yield session