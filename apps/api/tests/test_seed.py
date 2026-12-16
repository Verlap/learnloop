"""El seed carga 3 cursos de ejemplo publicados y se puede correr más de una vez."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Course, Lesson, User
from app.seed import seed


async def _count(session: AsyncSession, model: type[User | Course | Lesson]) -> int:
    return (await session.scalar(select(func.count()).select_from(model))) or 0


async def test_crea_3_cursos_publicados_con_4_a_6_lecciones(db_session: AsyncSession) -> None:
    await seed(db_session)

    courses = (await db_session.scalars(select(Course))).all()
    assert len(courses) == 3
    assert all(course.published for course in courses)
    for course in courses:
        positions = sorted(
            (
                await db_session.scalars(
                    select(Lesson.position).where(Lesson.course_id == course.id)
                )
            ).all()
        )
        assert 4 <= len(positions) <= 6, course.slug
        assert positions == list(range(1, len(positions) + 1)), course.slug


async def test_correrlo_dos_veces_no_duplica(db_session: AsyncSession) -> None:
    await seed(db_session)
    counts = [await _count(db_session, model) for model in (User, Course, Lesson)]

    await seed(db_session)

    assert [await _count(db_session, model) for model in (User, Course, Lesson)] == counts
