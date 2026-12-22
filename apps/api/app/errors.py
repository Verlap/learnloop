from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Body of every error response: `{ code, message, retryAfter? }`."""

    code: str
    message: str
    retry_after: int | None = Field(default=None, serialization_alias="retryAfter")


# Documents the 422 of the endpoints that take input, instead of FastAPI's default body.
INVALID_INPUT_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorResponse, "description": "The request is not valid"}
}


class ApiError(Exception):
    def __init__(
        self, status_code: int, code: str, message: str, retry_after: int | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = ErrorResponse(code=code, message=message, retry_after=retry_after)


def error_response(error: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content=error.body.model_dump(by_alias=True, exclude_none=True),
    )


async def _api_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ApiError):  # registered only for ApiError
        raise exc
    return error_response(exc)


async def _invalid_input_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):  # registered only for RequestValidationError
        raise exc
    # Name the fields, never their values: one of them may be a password.
    fields = sorted({".".join(str(part) for part in error["loc"][1:]) for error in exc.errors()})
    body = ErrorResponse(code="INVALID_INPUT", message=f"Invalid input: {', '.join(fields)}.")
    return JSONResponse(status_code=422, content=body.model_dump(exclude_none=True))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _invalid_input_handler)
    app.add_exception_handler(ApiError, _api_error_handler)
