"""How much the model is used. The quota of Gemini belongs to the whole project, not to a person.

The limit of a person resets as a whole, 24 hours after the first call. The limit of the app is
rolling, because it protects the quota: each call comes back 24 hours after it was made.
"""

import math
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import Db
from app.errors import ApiError, ErrorResponse
from app.models import GenerationRequest, User
from app.session import CurrentUser
from app.settings import Settings

router = APIRouter(tags=["usage"])

DAY = timedelta(hours=24)
_LOCK = 7301  # any number, as long as nothing else uses it


class UsageResponse(BaseModel):
    limit: int
    remaining: int
    # When all of it comes back. Null when nothing was used.
    resets_at: datetime | None


type Uses = list[tuple[datetime, int]]


def _reset_of(user: User, now: datetime) -> datetime | None:
    """When the current window of the person ends, or None if there is none."""
    if user.ai_window_start is None or now >= user.ai_window_start + DAY:
        return None
    return user.ai_window_start + DAY


def _used(db: Session, user: User, now: datetime) -> int:
    if _reset_of(user, now) is None:
        return 0
    calls = db.scalars(
        select(GenerationRequest.calls).where(
            GenerationRequest.user_id == user.id,
            GenerationRequest.created_at >= user.ai_window_start,
        )
    )
    return sum(calls)


def _recent(db: Session, now: datetime) -> Uses:
    """When and how many calls of everyone, in the last 24 hours and oldest first."""
    query = select(GenerationRequest.created_at, GenerationRequest.calls).where(
        GenerationRequest.created_at > now - DAY
    )
    return [(at, calls) for at, calls in db.execute(query.order_by(GenerationRequest.created_at))]


def _seconds_until(uses: Uses, calls: int, limit: int, now: datetime) -> int | None:
    """How long until that many calls fit in the limit, or None if they already do."""
    used = sum(made for _, made in uses)
    wait = None
    for at, made in uses:
        # Something bigger than the limit itself fits when nothing else was used.
        if used + calls <= limit:
            break
        used -= made
        wait = math.ceil((at + DAY - now).total_seconds())
    return wait


def reserve_calls(
    db: Session, settings: Settings, user_id: UUID, calls: int, now: datetime
) -> GenerationRequest:
    # Read again: another request may have started the window while this one waited for the lock.
    user = db.get_one(User, user_id, populate_existing=True)
    reset = _reset_of(user, now)
    used = _used(db, user, now)
    # Something bigger than the limit itself fits when nothing else was used.
    if reset is not None and used and used + calls > settings.ai_calls_per_user:
        seconds = math.ceil((reset - now).total_seconds())
        raise ApiError(429, "RATE_LIMITED", "Your daily limit was reached.", seconds)
    wait = _seconds_until(_recent(db, now), calls, settings.ai_calls_total, now)
    if wait is not None:
        raise ApiError(429, "DEMO_LIMIT_REACHED", "The daily limit of the app was reached.", wait)
    if reset is None:
        user.ai_window_start = now
    request = GenerationRequest(user_id=user_id, created_at=now, calls=calls)
    db.add(request)
    return request


def lock_usage(db: Session) -> None:
    """One request at a time until the commit, so that simultaneous ones cannot pass the limits."""
    db.execute(text("SELECT pg_advisory_xact_lock(:lock)"), {"lock": _LOCK})


@router.get(
    "/usage",
    response_model=UsageResponse,
    responses={401: {"model": ErrorResponse, "description": "No session, or it has expired"}},
)
def get_usage(user: CurrentUser, request: Request, db: Db) -> UsageResponse:
    limit = request.app.state.settings.ai_calls_per_user
    now = request.app.state.clock()
    return UsageResponse(
        limit=limit,
        remaining=max(0, limit - _used(db, user, now)),
        resets_at=_reset_of(user, now),
    )
