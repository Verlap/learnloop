"""API pública de cursos: catálogo, detalle y lección. Solo expone cursos publicados."""

from typing import Annotated

from fastapi import APIRouter, Path, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionDep
from app.errors import NOT_FOUND_RESPONSE, VALIDATION_ERROR_RESPONSE, NotFoundError
from app.models import Course, Lesson
from app.schemas import CourseDetail, CourseListResponse, CourseSummary, LessonDetail, LessonSummary

router = APIRouter(prefix="/courses", tags=["courses"], responses=VALIDATION_ERROR_RESPONSE)


def _escape_like(text: str) -> str:
    """Escapa los comodines de LIKE para buscar el texto tal cual."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def _get_published_course(session: AsyncSession, slug: str) -> Course:
    course = await session.scalar(
        select(Course).where(Course.slug == slug, Course.published.is_(True))
    )
    if course is None:
        # El mismo error para inexistente y no publicado: no se revela que existe un borrador.
        raise NotFoundError("Curso no encontrado.")
    return course


@router.get("", response_model=CourseListResponse)
async def list_courses(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    q: Annotated[str | None, Query(max_length=100, description="Busca en el título")] = None,
) -> CourseListResponse:
    filters = [Course.published.is_(True)]
    if q and q.strip():
        filters.append(Course.title.ilike(f"%{_escape_like(q.strip())}%", escape="\\"))

    total = await session.scalar(select(func.count()).select_from(Course).where(*filters))
    courses = await session.scalars(
        select(Course).where(*filters).order_by(Course.title, Course.id).limit(limit).offset(offset)
    )
    return CourseListResponse(
        items=[CourseSummary.model_validate(course) for course in courses],
        total=total or 0,
        limit=limit,
        offset=offset,
    )


@router.get("/{slug}", response_model=CourseDetail, responses=NOT_FOUND_RESPONSE)
async def get_course(slug: str, session: SessionDep) -> CourseDetail:
    course = await _get_published_course(session, slug)
    lessons = await session.scalars(
        select(Lesson).where(Lesson.course_id == course.id).order_by(Lesson.position)
    )
    return CourseDetail(
        **CourseSummary.model_validate(course).model_dump(),
        lessons=[LessonSummary.model_validate(lesson) for lesson in lessons],
    )


@router.get("/{slug}/lessons/{position}", response_model=LessonDetail, responses=NOT_FOUND_RESPONSE)
async def get_lesson(
    slug: str, position: Annotated[int, Path(ge=1)], session: SessionDep
) -> LessonDetail:
    course = await _get_published_course(session, slug)
    lesson = await session.scalar(
        select(Lesson).where(Lesson.course_id == course.id, Lesson.position == position)
    )
    if lesson is None:
        raise NotFoundError("Lección no encontrada.")
    return LessonDetail.model_validate(lesson)
