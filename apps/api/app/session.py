"""The session: a signed token in a cookie that only the browser and the API can read."""

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import User
from app.settings import Settings

COOKIE_NAME = "session"
LIFETIME = timedelta(days=7)
REISSUE_BELOW = timedelta(days=3)
_ALGORITHM = "HS256"


def start_session(request: Request, response: Response, user_id: UUID) -> None:
    settings: Settings = request.app.state.settings
    expires_at: datetime = request.app.state.clock() + LIFETIME
    token = jwt.encode(
        {"sub": str(user_id), "exp": expires_at}, settings.jwt_secret, algorithm=_ALGORITHM
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(LIFETIME.total_seconds()),
        httponly=True,
        secure=True,
        samesite="lax",
    )


def end_session(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=True, samesite="lax")


def _read_token(token: str, secret: str) -> tuple[UUID, datetime] | None:
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[_ALGORITHM],
            # The expiry is checked by the caller, against the app's clock.
            options={"require": ["sub", "exp"], "verify_exp": False},
        )
        return UUID(claims["sub"]), datetime.fromtimestamp(claims["exp"], UTC)
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        return None


def get_current_user(
    request: Request, response: Response, db: Annotated[Session, Depends(get_db)]
) -> User:
    unauthorized = ApiError(401, "UNAUTHORIZED", "Log in to continue.")
    session = _read_token(
        request.cookies.get(COOKIE_NAME, ""), request.app.state.settings.jwt_secret
    )
    if session is None:
        raise unauthorized
    user_id, expires_at = session
    remaining: timedelta = expires_at - request.app.state.clock()
    if remaining <= timedelta(0):
        raise unauthorized
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    if remaining < REISSUE_BELOW:
        start_session(request, response, user.id)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
