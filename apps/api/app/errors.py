from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Body of every error response: `{ code, message, retryAfter? }`."""

    code: str
    message: str
    retry_after: int | None = Field(default=None, serialization_alias="retryAfter")


class ApiError(Exception):
    def __init__(
        self, status_code: int, code: str, message: str, retry_after: int | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = ErrorResponse(code=code, message=message, retry_after=retry_after)


async def _api_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ApiError):  # registered only for ApiError
        raise exc
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.body.model_dump(by_alias=True, exclude_none=True),
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error_handler)
