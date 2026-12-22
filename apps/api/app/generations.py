import math
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Db
from app.errors import INVALID_INPUT_RESPONSE, ApiError, ErrorResponse
from app.generation_schemas import (
    GenerationDetailResponse,
    GenerationInput,
    GenerationResponse,
    SummaryContent,
)
from app.generation_worker import fail_lost, run_generation
from app.materials import NOT_FOUND_RESPONSE, OwnMaterial
from app.models import Generation, GenerationRequest, Material, Summary, User
from app.session import CurrentUser

router = APIRouter(
    tags=["generations"],
    responses={
        **INVALID_INPUT_RESPONSE,
        **NOT_FOUND_RESPONSE,
        401: {"model": ErrorResponse, "description": "No session, or it has expired"},
    },
)

DAILY_LIMIT = 10
DAY = timedelta(hours=24)


@router.post(
    "/materials/{material_id}/generations",
    status_code=202,
    response_model=GenerationResponse,
    responses={
        200: {"model": GenerationResponse, "description": "It already existed"},
        429: {"model": ErrorResponse, "description": "The daily limit was reached"},
    },
)
def create_generation(
    body: GenerationInput,
    material: OwnMaterial,
    user: CurrentUser,
    request: Request,
    response: Response,
    background: BackgroundTasks,
    db: Db,
) -> Generation:
    now: datetime = request.app.state.clock()
    fail_lost(db, now)
    # One request at a time per person, so that simultaneous ones cannot pass the limit.
    db.execute(select(User.id).where(User.id == user.id).with_for_update())

    options = body.options.model_dump()
    existing = db.scalar(
        select(Generation)
        .where(
            Generation.material_id == material.id,
            Generation.kind == body.kind,
            Generation.options == options,
            Generation.status.in_(["pending"] if body.regenerate else ["pending", "ready"]),
        )
        .order_by(Generation.created_at.desc())
        .limit(1)
    )
    if existing is not None:
        response.status_code = 200
        return existing

    _count_towards_limit(db, user.id, now)
    generation = Generation(
        material_id=material.id, kind=body.kind, options=options, status="pending", created_at=now
    )
    db.add(generation)
    db.commit()
    background.add_task(
        run_generation, request.app.state.engine, request.app.state.model, generation.id
    )
    return generation


def _count_towards_limit(db: Session, user_id: UUID, now: datetime) -> None:
    recent = db.scalars(
        select(GenerationRequest.created_at)
        .where(GenerationRequest.user_id == user_id, GenerationRequest.created_at > now - DAY)
        .order_by(GenerationRequest.created_at.desc())
        .limit(DAILY_LIMIT)
    ).all()
    if len(recent) == DAILY_LIMIT:
        retry_after = math.ceil((recent[-1] + DAY - now).total_seconds())
        raise ApiError(429, "RATE_LIMITED", "The daily limit was reached.", retry_after)
    db.add(GenerationRequest(user_id=user_id, created_at=now))


@router.get("/generations/{generation_id}", response_model=GenerationDetailResponse)
def get_generation(
    generation_id: UUID, user: CurrentUser, request: Request, db: Db
) -> GenerationDetailResponse:
    fail_lost(db, request.app.state.clock())
    row = db.execute(
        select(Generation, Material)
        .join(Material, Material.id == Generation.material_id)
        .where(Generation.id == generation_id, Material.user_id == user.id)
    ).one_or_none()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "The generation does not exist.")
    generation, material = row

    content = None
    if generation.status == "ready":
        blocks = db.get_one(Summary, generation.id).blocks
        included = {block["topic_id"] for block in blocks if block["kind"] != "ai_example"}
        content = SummaryContent.model_validate(
            {
                "blocks": blocks,
                "missing_topics": [
                    topic.title for topic in material.topics if str(topic.id) not in included
                ],
            }
        )
    base = GenerationResponse.model_validate(generation)
    return GenerationDetailResponse(**base.model_dump(), content=content)
