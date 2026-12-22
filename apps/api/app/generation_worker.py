"""The work behind a generation, done after the API has answered."""

import logging
from collections.abc import Sequence
from datetime import datetime, timedelta
from time import monotonic
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.content import Citation, make_outline, make_summary
from app.content import Material as MaterialText
from app.llm import DeadlineModel, LanguageModel, ModelError
from app.models import Generation, Material, Section, Summary, Topic

logger = logging.getLogger(__name__)

LOST_AFTER = timedelta(minutes=5)
# The work gives up before it can be taken for lost.
MAX_SECONDS = 280
_FAILED = {"status": "failed", "error_code": "GENERATION_FAILED"}


def fail_lost(db: Session, now: datetime) -> None:
    """Fail the generations that stopped with the API and will never end."""
    db.execute(
        update(Generation)
        .where(Generation.status == "pending", Generation.created_at < now - LOST_AFTER)
        .values(_FAILED)
    )
    db.commit()


def fail_lost_on_startup(engine: Engine, now: datetime) -> None:
    try:
        with Session(engine) as db:
            fail_lost(db, now)
    except SQLAlchemyError:
        # The API still starts, so that /health can say that the database does not respond.
        logger.warning("Could not look for lost generations: the database does not respond")


def run_generation(engine: Engine, model: LanguageModel, generation_id: UUID) -> None:
    try:
        _run(engine, DeadlineModel(model, MAX_SECONDS, monotonic), generation_id)
    except Exception as exc:
        # Whatever happens, it must not stay pending. The log never includes the material.
        if isinstance(exc, ModelError):
            logger.warning("Generation %s failed: %s", generation_id, exc)
        else:
            logger.exception("Generation %s failed", generation_id)
        with Session(engine) as db:
            _finish(db, generation_id, _FAILED)
            db.commit()


def _finish(db: Session, generation_id: UUID, values: dict[str, str]) -> bool:
    """Close it, unless it was deleted or given up as lost meanwhile."""
    closed = db.scalar(
        update(Generation)
        .where(Generation.id == generation_id, Generation.status == "pending")
        .values(values)
        .returning(Generation.id)
    )
    return closed is not None


def _run(engine: Engine, model: LanguageModel, generation_id: UUID) -> None:
    # No connection stays open while the model answers, which can take minutes.
    with Session(engine, expire_on_commit=False) as db:
        generation = db.get_one(Generation, generation_id)
        material = db.get_one(Material, generation.material_id)
        sections = list(material.sections)
        topics = list(material.topics)
        has_outline = material.main_idea is not None

    text = MaterialText([section.text for section in sections])
    if not has_outline:
        topics = _add_outline(engine, model, material.id, sections, text)

    blocks = make_summary(
        model, text, [topic.title for topic in topics], generation.options["style"]
    )

    with Session(engine) as db:
        if not _finish(db, generation_id, {"status": "ready"}):
            return
        stored = [
            {
                "kind": block.kind,
                "topic_id": str(topics[block.topic - 1].id),
                "heading": block.heading,
                "body_md": block.body,
                "citations": _stored(block.citations, sections),
            }
            for block in blocks
        ]
        db.add(Summary(generation_id=generation_id, blocks=stored))
        db.commit()


def _add_outline(
    engine: Engine,
    model: LanguageModel,
    material_id: UUID,
    sections: Sequence[Section],
    text: MaterialText,
) -> list[Topic]:
    outline = make_outline(model, text)

    with Session(engine, expire_on_commit=False) as db:
        # Two generations can get here at once: the first one decides the topics.
        material = db.scalars(
            select(Material).where(Material.id == material_id).with_for_update()
        ).one()
        if material.main_idea is None:
            own_sections = list(material.sections)
            material.main_idea = {
                "text": outline.main_idea.text,
                "citations": _stored(outline.main_idea.citations, sections),
            }
            material.topics = [
                Topic(
                    position=position,
                    title=topic.title,
                    citations=_stored(topic.citations, sections),
                    sections=[own_sections[number - 1] for number in sorted(set(topic.sections))],
                )
                for position, topic in enumerate(outline.topics)
            ]
        topics = list(material.topics)
        db.commit()
        return topics


def _stored(citations: Sequence[Citation], sections: Sequence[Section]) -> list[dict[str, Any]]:
    return [
        {"section_id": str(sections[citation.section - 1].id), "quote": citation.quote}
        for citation in citations
    ]
