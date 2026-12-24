"""How much the model is used. The quota of Gemini belongs to the whole project, not to a person."""

import math
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import Db
from app.errors import ApiError, ErrorResponse
from app.models import GenerationRequest
from app.session import CurrentUser
from app.settings import Settings

router = APIRouter(tags=["usage"])

DAY = timedelta(hours=24)
_LOCK = 7301  # any number, as long as nothing else uses it


class UsageResponse(BaseModel):
    limit: int
    remaining: int


type Uses = list[tuple[datetime, int]]


def _recent(db: Session, now: datetime, user_id: UUID | None) -> Uses:
    """When and how many calls, in the last 24 hours and oldest first."""
    query = select(GenerationRequest.created_at, GenerationRequest.calls).where(
        GenerationRequest.created_at > now - DAY
    )
    if user_id is not None:
        query = query.where(GenerationRequest.user_id == user_id)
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
    wait = _seconds_until(_recent(db, now, user_id), calls, settings.ai_calls_per_user, now)
    if wait is not None:
        raise ApiError(429, "RATE_LIMITED", "Your daily limit was reached.", wait)
    wait = _seconds_until(_recent(db, now, None), calls, settings.ai_calls_total, now)
    if wait is not None:
        raise ApiError(429, "DEMO_LIMIT_REACHED", "The daily limit of the app was reached.", wait)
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
    used = sum(calls for _, calls in _recent(db, request.app.state.clock(), user.id))
    return UsageResponse(limit=limit, remaining=max(0, limit - used))
