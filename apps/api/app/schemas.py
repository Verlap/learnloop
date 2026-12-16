"""Modelos de respuesta de la API pública de cursos."""

from pydantic import BaseModel, ConfigDict

from app.models import Level


class _FromAttributes(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CourseSummary(_FromAttributes):
    slug: str
    title: str
    summary: str
    level: Level


class CourseListResponse(BaseModel):
    items: list[CourseSummary]
    total: int
    limit: int
    offset: int


class LessonSummary(_FromAttributes):
    id: int
    position: int
    title: str
    minutes: int


class CourseDetail(CourseSummary):
    lessons: list[LessonSummary]


class LessonDetail(LessonSummary):
    body_md: str
