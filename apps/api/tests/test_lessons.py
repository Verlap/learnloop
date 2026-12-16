"""GET /courses/{slug}/lessons/{position}: una lección con su cuerpo en Markdown."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import create_course, create_lesson, create_teacher


async def test_devuelve_la_leccion_con_su_markdown(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    course = await create_course(db_session, teacher, title="React básico", slug="react-basico")
    await create_lesson(db_session, course, position=1)
    lesson = await create_lesson(
        db_session,
        course,
        position=2,
        title="Estado",
        body_md="## Estado\n\nUsa `useState`.",
        minutes=12,
    )

    response = await client.get("/courses/react-basico/lessons/2")

    assert response.status_code == 200
    assert response.json() == {
        "id": lesson.id,
        "position": 2,
        "title": "Estado",
        "minutes": 12,
        "body_md": "## Estado\n\nUsa `useState`.",
    }


async def test_posicion_inexistente_responde_404(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    course = await create_course(db_session, teacher, title="React básico", slug="react-basico")
    await create_lesson(db_session, course, position=1)

    response = await client.get("/courses/react-basico/lessons/9")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


async def test_leccion_de_curso_no_publicado_responde_404(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    course = await create_course(
        db_session, teacher, title="Borrador", slug="borrador", published=False
    )
    await create_lesson(db_session, course, position=1)

    response = await client.get("/courses/borrador/lessons/1")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


@pytest.mark.parametrize("position", ["0", "abc"])
async def test_posicion_invalida_responde_422(client: AsyncClient, position: str) -> None:
    response = await client.get(f"/courses/react-basico/lessons/{position}")

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert [detail["field"] for detail in body["details"]] == ["position"]
