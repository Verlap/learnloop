"""Formato de error común de la API: { code, message, details? }."""

from typing import Any, cast

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ApiError(Exception):
    """Error de negocio con su código y mensaje para el cliente."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class NotFoundError(ApiError):
    def __init__(self, message: str) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "NOT_FOUND", message)


# Errores que lanza el propio framework (ruta inexistente, método no permitido, etc.).
_HTTP_ERRORS: dict[int, tuple[str, str]] = {
    status.HTTP_400_BAD_REQUEST: ("BAD_REQUEST", "La petición no es válida."),
    status.HTTP_401_UNAUTHORIZED: ("UNAUTHORIZED", "Necesitas iniciar sesión."),
    status.HTTP_403_FORBIDDEN: ("FORBIDDEN", "No tienes permiso para esta acción."),
    status.HTTP_404_NOT_FOUND: ("NOT_FOUND", "Recurso no encontrado."),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("METHOD_NOT_ALLOWED", "Método no permitido."),
}


def _error_response(
    status_code: int, code: str, message: str, details: list[ErrorDetail] | None = None
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, details=details)
    return JSONResponse(status_code=status_code, content=body.model_dump(exclude_none=True))


async def _api_error_handler(_: Request, exc: Exception) -> JSONResponse:
    error = cast(ApiError, exc)
    return _error_response(error.status_code, error.code, error.message)


async def _http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    status_code = cast(StarletteHTTPException, exc).status_code
    code, message = _HTTP_ERRORS.get(status_code, ("HTTP_ERROR", "Error en la petición."))
    return _error_response(status_code, code, message)


def _field_name(location: tuple[Any, ...]) -> str:
    # ("query", "limit") -> "limit"; ("body", "user", "email") -> "user.email"
    parts = location[1:] if len(location) > 1 else location
    return ".".join(str(part) for part in parts)


async def _validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    details = [
        ErrorDetail(field=_field_name(tuple(error["loc"])), message=error["msg"])
        for error in cast(RequestValidationError, exc).errors()
    ]
    return _error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "VALIDATION_ERROR",
        "Los datos enviados no son válidos.",
        details,
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)


# Para documentar los errores en OpenAPI (y en los tipos generados).
NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "No encontrado"}
}
VALIDATION_ERROR_RESPONSE: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErrorResponse,
        "description": "Parámetros inválidos",
    }
}
