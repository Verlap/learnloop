"""GET /courses: catálogo público de cursos publicados."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Level
from tests.factories import create_course, create_teacher


async def test_solo_lista_cursos_publicados(client: AsyncClient, db_session: AsyncSession) -> None:
    teacher = await create_teacher(db_session)
    await create_course(db_session, teacher, title="Publicado", slug="publicado")
    await create_course(db_session, teacher, title="Borrador", slug="borrador", published=False)

    response = await client.get("/courses")

    assert response.status_code == 200
    body = response.json()
    assert [course["slug"] for course in body["items"]] == ["publicado"]
    assert body["total"] == 1


async def test_sin_parametros_devuelve_la_primera_pagina_de_20(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    for number in range(1, 26):
        await create_course(db_session, teacher, title=f"Curso {number:02d}")

    response = await client.get("/courses")

    assert response.status_code == 200
    body = response.json()
    assert body["limit"] == 20
    assert body["offset"] == 0
    assert body["total"] == 25
    assert len(body["items"]) == 20


async def test_limit_y_offset_paginan(client: AsyncClient, db_session: AsyncSession) -> None:
    teacher = await create_teacher(db_session)
    for number in range(1, 26):
        await create_course(db_session, teacher, title=f"Curso {number:02d}")

    response = await client.get("/courses", params={"limit": 10, "offset": 20})

    assert response.status_code == 200
    body = response.json()
    assert [course["title"] for course in body["items"]] == [
        "Curso 21",
        "Curso 22",
        "Curso 23",
        "Curso 24",
        "Curso 25",
    ]
    assert body["total"] == 25
    assert body["limit"] == 10
    assert body["offset"] == 20


async def test_ordena_por_titulo_de_la_a_a_la_z(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    for title in ["Zeta", "Alfa", "Beta"]:
        await create_course(db_session, teacher, title=title)

    response = await client.get("/courses")

    assert [course["title"] for course in response.json()["items"]] == ["Alfa", "Beta", "Zeta"]


async def test_q_filtra_por_titulo_sin_distinguir_mayusculas(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    await create_course(db_session, teacher, title="React básico", slug="react-basico")
    await create_course(db_session, teacher, title="Hooks de REACT", slug="hooks-de-react")
    await create_course(db_session, teacher, title="Python desde cero", slug="python")

    response = await client.get("/courses", params={"q": "react"})

    assert response.status_code == 200
    body = response.json()
    assert [course["slug"] for course in body["items"]] == ["hooks-de-react", "react-basico"]
    assert body["total"] == 2


async def test_cada_curso_trae_slug_titulo_resumen_y_nivel(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    teacher = await create_teacher(db_session)
    await create_course(
        db_session,
        teacher,
        title="React básico",
        slug="react-basico",
        summary="Componentes, props y estado.",
        level=Level.intermediate,
    )

    response = await client.get("/courses")

    item = response.json()["items"][0]
    assert item["slug"] == "react-basico"
    assert item["title"] == "React básico"
    assert item["summary"] == "Componentes, props y estado."
    assert item["level"] == "intermediate"


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ({"limit": "0"}, "limit"),
        ({"limit": "51"}, "limit"),
        ({"limit": "abc"}, "limit"),
        ({"offset": "-1"}, "offset"),
    ],
)
async def test_parametros_invalidos_responden_422_con_el_formato_comun(
    client: AsyncClient, query: dict[str, str], field: str
) -> None:
    response = await client.get("/courses", params=query)

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert isinstance(body["message"], str) and body["message"]
    assert [detail["field"] for detail in body["details"]] == [field]
    assert all(isinstance(detail["message"], str) for detail in body["details"])
