import os

import psycopg
from fastapi import FastAPI, HTTPException, status

from app.api.router import api_router

app = FastAPI(title="Game Store")
app.include_router(api_router)

@app.get("/health")
def health_check() -> dict[str, str]:
  return {"status": "ok"}

@app.get("/ready")
def readiness_check() -> dict[str, str]:
  try:
    with psycopg.connect(
      host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
      port=os.getenv("POSTGRES_PORT", "5432"),
      dbname=os.environ["POSTGRES_DB"],
      user=os.environ["POSTGRES_USER"],
      password=os.environ["POSTGRES_PASSWORD"],
      connect_timeout=3,
    ) as connection:
      connection.execute("SELECT 1").fetchone()

  except (KeyError, psycopg.OperationalError):
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="Database unavailable"
    ) from None

  return {"status": "ready"}