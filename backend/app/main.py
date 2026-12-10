from fastapi import FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.api.dependencies import DbSession
from app.api.router import api_router

app = FastAPI(title="Game Store")
app.include_router(api_router)


@app.get("/health")
def health_check() -> dict[str, str]:
  return {"status": "ok"}


@app.get("/ready")
def readiness_check(db: DbSession) -> dict[str, str]:
  try:
    db.execute(text("SELECT 1")).scalar_one()
  except OperationalError:
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="Database unavailable",
    ) from None

  return {"status": "ready"}
