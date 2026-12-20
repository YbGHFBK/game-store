from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.api.dependencies import DbSession
from app.api.errors import (
  DomainError,
  domain_error_response,
  http_error_response,
  internal_error_response,
  validation_error_response,
)
from app.api.limits import BodyLimit
from app.api.request_log import RequestLog
from app.api.router import api_router

app = FastAPI(title="Game Store", version="1.0.0")
app.include_router(api_router)
app.add_middleware(BodyLimit)
app.add_middleware(RequestLog)
app.add_exception_handler(DomainError, domain_error_response)


app.add_exception_handler(RequestValidationError, validation_error_response)
app.add_exception_handler(StarletteHTTPException, http_error_response)
app.add_exception_handler(Exception, internal_error_response)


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


class StorefrontFiles(StaticFiles):
  async def get_response(self, path: str, scope: Scope) -> Response:
    response = await super().get_response(path, scope)
    # Module URLs stay the same between edits. Revalidate before reusing them.
    response.headers["Cache-Control"] = "no-cache"
    return response


FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/ui", StorefrontFiles(directory=FRONTEND), name="ui")


@app.get("/", include_in_schema=False)
def storefront():
  return FileResponse(FRONTEND / "index.html", headers={"Cache-Control": "no-cache"})
