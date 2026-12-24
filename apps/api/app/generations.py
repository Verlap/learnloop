from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Request, Response
from sqlalchemy import select

from app.content import EXTRA_KINDS, Style, estimate_calls
from app.content import Material as MaterialText
from app.db import Db
from app.errors import INVALID_INPUT_RESPONSE, ApiError, ErrorResponse
from app.generation_schemas import (
    GenerationDetailResponse,
    GenerationInput,
    GenerationResponse,
    SummaryContent,
)
from app.generation_worker import fail_lost, plan_of, run_generation
from app.materials import NOT_FOUND_RESPONSE, OwnMaterial
from app.models import Generation, Material, Summary, Topic
from app.session import CurrentUser
from app.usage import lock_usage, reserve_calls

router = APIRouter(
    tags=["generations"],
    responses={
        **INVALID_INPUT_RESPONSE,
        **NOT_FOUND_RESPONSE,
        401: {"model": ErrorResponse, "description": "No session, or it has expired"},
    },
)

# The styles that promise to explain everything. The others only answer for whole topics.
COMPLETE_STYLES = ("detailed", "study_guide")


@router.post(
    "/materials/{material_id}/generations",
    status_code=202,
    response_model=GenerationResponse,
    responses={
        200: {"model": GenerationResponse, "description": "It already existed"},
        429: {"model": ErrorResponse, "description": "RATE_LIMITED or DEMO_LIMIT_REACHED"},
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
    lock_usage(db)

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

    calls = _expected_calls(material, body.options.style)
    usage = reserve_calls(db, request.app.state.settings, user.id, calls, now)
    generation = Generation(
        material_id=material.id, kind=body.kind, options=options, status="pending", created_at=now
    )
    db.add(generation)
    db.commit()
    background.add_task(
        run_generation, request.app.state.engine, request.app.state.model, generation.id, usage.id
    )
    return generation


def _expected_calls(material: Material, style: Style) -> int:
    text = MaterialText([section.text for section in material.sections])
    topics = plan_of(material) if material.main_idea is not None else None
    return estimate_calls(text, topics, style)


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
        summary = db.get_one(Summary, generation.id)
        blocks = summary.blocks
        content = SummaryContent.model_validate(
            {
                "blocks": blocks,
                "missing_topics": [
                    topic.title for topic, points in _covered(material, blocks) if points is None
                ],
                "missing_points": _missing_points(material, summary)
                if generation.options["style"] in COMPLETE_STYLES
                else [],
            }
        )
    base = GenerationResponse.model_validate(generation)
    return GenerationDetailResponse(**base.model_dump(), content=content)


def _covered(
    material: Material, blocks: list[dict[str, Any]]
) -> list[tuple[Topic, set[int] | None]]:
    """Each topic with the points that were explained, or None if it is missing as a whole."""
    points: dict[str, set[int]] = {}
    for block in blocks:
        if block["kind"] not in EXTRA_KINDS:
            points.setdefault(block["topic_id"], set()).update(block.get("points", []))
    return [(topic, points.get(str(topic.id))) for topic in material.topics]


def _missing_points(material: Material, summary: Summary) -> list[dict[str, Any]]:
    """By topic, the points and then the notes that were not explained."""
    missing = []
    for topic, covered in _covered(material, summary.blocks):
        if covered is None:
            continue
        titles = [p["title"] for number, p in enumerate(topic.points) if number not in covered]
        named = {title.casefold() for title in titles}
        for note in summary.missing:
            if note["topic_id"] == str(topic.id) and note["title"].casefold() not in named:
                named.add(note["title"].casefold())
                titles.append(note["title"])
        if titles:
            missing.append({"topic": topic.title, "points": titles})
    return missing
