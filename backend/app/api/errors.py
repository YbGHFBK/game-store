from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class DomainError(Exception):
  status = 409


class NotFound(DomainError):
  status = 404


class Forbidden(DomainError):
  status = 403


async def domain_error_response(request: Request, exc: DomainError) -> JSONResponse:
  return error_response(exc.status, str(exc))


def error_response(status: int, detail: str | list, headers=None) -> JSONResponse:
  response = JSONResponse(
    status_code=status, content={"detail": detail}, headers=headers
  )
  response.headers["Cache-Control"] = "no-store"
  return response


async def http_error_response(request: Request, exc: HTTPException) -> JSONResponse:
  return error_response(exc.status_code, exc.detail, exc.headers)


async def internal_error_response(request: Request, exc: Exception) -> JSONResponse:
  return error_response(500, "Internal server error")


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
  return error_response(422, detail)
