from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.errors import ApiError, error_response

MAX_FILE_BYTES = 4 * 1024 * 1024
# Room for what surrounds the file in a form.
MAX_BODY_BYTES = MAX_FILE_BYTES + 64 * 1024


def too_large() -> ApiError:
    return ApiError(413, "FILE_TOO_LARGE", "The limit is 4 MB.")


class BodyLimitMiddleware:
    """Stops reading a request body once it passes the limit, whether or not it says its size."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = dict(scope["headers"]).get(b"content-length", b"0")
        if declared.isdigit() and int(declared) > MAX_BODY_BYTES:
            await error_response(too_large())(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > MAX_BODY_BYTES:
                raise too_large()
            return message

        await self.app(scope, limited_receive, send)
