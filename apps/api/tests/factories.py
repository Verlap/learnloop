"""Funciones para crear datos de prueba dentro de la sesión con rollback."""

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Course, Lesson, Level, Role, User


async def create_teacher(session: AsyncSession, email: str = "docente@learnloop.test") -> User:
    teacher = User(email=email, password_hash="!", name="Docente de prueba", role=Role.teacher)
    session.add(teacher)
    await session.flush()
    return teacher


async def create_course(
    session: AsyncSession,
    teacher: User,
    *,
    title: str,
    slug: str | None = None,
    summary: str = "Resumen del curso",
    level: Level = Level.beginner,
    published: bool = True,
) -> Course:
    course = Course(
        slug=slug or f"curso-{uuid4().hex[:8]}",
        title=title,
        summary=summary,
        level=level,
        published=published,
        teacher_id=teacher.id,
    )
    session.add(course)
    await session.flush()
    return course


async def create_lesson(
    session: AsyncSession,
    course: Course,
    *,
    position: int,
    title: str | None = None,
    body_md: str = "# Lección\n\nContenido.",
    minutes: int = 10,
) -> Lesson:
    lesson = Lesson(
        course_id=course.id,
        position=position,
        title=title or f"Lección {position}",
        body_md=body_md,
        minutes=minutes,
    )
    session.add(lesson)
    await session.flush()
    return lesson
