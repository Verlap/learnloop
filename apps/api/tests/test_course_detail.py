"""GET /courses/{slug}: detalle de un curso publicado con su lista de lecciones."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import create_course, create_lesson, create_teacher


async def test_devuelve_el_curso_con_sus_lecciones_ordenadas_y_sin_cuerpo(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    course = await create_course(
        db_session, teacher, title="React básico", slug="react-basico", summary="Lo esencial."
    )
    # Se insertan desordenadas a propósito.
    for position in [3, 1, 2]:
        await create_lesson(
            db_session, course, position=position, title=f"Tema {position}", minutes=position * 5
        )

    response = await client.get("/courses/react-basico")

    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "react-basico"
    assert body["title"] == "React básico"
    assert body["summary"] == "Lo esencial."
    assert body["level"] == "beginner"
    assert [lesson["position"] for lesson in body["lessons"]] == [1, 2, 3]
    assert [lesson["title"] for lesson in body["lessons"]] == ["Tema 1", "Tema 2", "Tema 3"]
    assert [lesson["minutes"] for lesson in body["lessons"]] == [5, 10, 15]
    for lesson in body["lessons"]:
        assert isinstance(lesson["id"], int)
        assert "body_md" not in lesson


async def test_curso_inexistente_responde_404(client: AsyncClient) -> None:
    response = await client.get("/courses/no-existe")

    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "NOT_FOUND"
    assert isinstance(body["message"], str) and body["message"]


async def test_curso_no_publicado_responde_el_mismo_404(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    await create_course(db_session, teacher, title="Borrador", slug="borrador", published=False)

    unpublished = await client.get("/courses/borrador")
    missing = await client.get("/courses/no-existe")

    # Misma respuesta: no se revela que el borrador existe.
    assert unpublished.status_code == 404
    assert unpublished.json() == missing.json()
