from fastapi import Request
from fastapi.responses import JSONResponse


class DomainError(Exception):
  status = 409


class NotFound(DomainError):
  status = 404


class Forbidden(DomainError):
  status = 403


async def domain_error_response(request: Request, exc: DomainError) -> JSONResponse:
  return JSONResponse(status_code=exc.status, content={"detail": str(exc)})
