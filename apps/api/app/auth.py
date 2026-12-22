from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import INVALID_INPUT_RESPONSE, ApiError, ErrorResponse
from app.login_limit import LoginLimiter
from app.models import User
from app.passwords import hash_password, verify_password
from app.session import CurrentUser, end_session, start_session

router = APIRouter(prefix="/auth", tags=["auth"])

Db = Annotated[Session, Depends(get_db)]


def _without_null(value: str) -> str:
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("Null characters are not allowed")
    return value


class RegisterRequest(BaseModel):
    name: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
        AfterValidator(_without_null),
    ]
    email: Annotated[EmailStr, AfterValidator(str.lower)]
    password: Annotated[str, StringConstraints(min_length=10, max_length=128)]


class LoginRequest(BaseModel):
    # Any text is accepted as an email: a malformed one is just a failed login.
    email: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_lower=True, max_length=320),
        AfterValidator(_without_null),
    ]
    password: Annotated[str, StringConstraints(max_length=128)]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    name: str
    created_at: datetime


@router.post(
    "/register",
    status_code=201,
    response_model=UserResponse,
    responses={
        **INVALID_INPUT_RESPONSE,
        409: {"model": ErrorResponse, "description": "The email already has an account"},
    },
)
def register(body: RegisterRequest, request: Request, response: Response, db: Db) -> User:
    user = User(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        created_at=request.app.state.clock(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.") from exc
    start_session(request, response, user.id)
    return user


@router.post(
    "/login",
    response_model=UserResponse,
    responses={
        **INVALID_INPUT_RESPONSE,
        401: {"model": ErrorResponse, "description": "Wrong email or password"},
        429: {"model": ErrorResponse, "description": "Too many failed attempts for this email"},
    },
)
def login(body: LoginRequest, request: Request, response: Response, db: Db) -> User:
    limiter: LoginLimiter = request.app.state.login_limiter
    retry_after = limiter.start_attempt(body.email)
    if retry_after is not None:
        raise ApiError(429, "RATE_LIMITED", "Too many failed attempts.", retry_after)

    user = db.scalar(select(User).where(User.email == body.email))
    if not verify_password(user.password_hash if user else None, body.password) or user is None:
        raise ApiError(401, "UNAUTHORIZED", "The email or the password is not correct.")

    limiter.clear(body.email)
    start_session(request, response, user.id)
    return user


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    end_session(response)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse, "description": "No session, or it has expired"}},
)
def me(user: CurrentUser) -> User:
    return user
