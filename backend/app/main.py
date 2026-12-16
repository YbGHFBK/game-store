from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.api.dependencies import DbSession
from app.api.errors import DomainError, domain_error_response
from app.api.router import api_router

app = FastAPI(title="Game Store")
app.include_router(api_router)
app.add_exception_handler(DomainError, domain_error_response)


@app.exception_handler(RequestValidationError)
async def validation_error_response(request: Request, exc: RequestValidationError):
  detail = []
  for error in exc.errors():
    kind = error["type"]
    location = error["loc"]
    message = {
      "missing": "Field required",
      "extra_forbidden": "Extra inputs are not permitted",
      "json_invalid": "Invalid JSON",
    }.get(kind, "Invalid value")
    if location in (("body", "password"), ("body", "new_password")) and kind in (
      "too_short",
      "too_long",
    ):
      limit = "min_length" if kind == "too_short" else "max_length"
      bound = "at least" if kind == "too_short" else "at most"
      message = f"Password must contain {bound} {error['ctx'][limit]} characters"
    detail.append({"type": kind, "loc": location, "msg": message})
  return JSONResponse(status_code=422, content={"detail": detail})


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
