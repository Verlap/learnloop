from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.accounts import register
from tests.conftest import FakeClock
from tests.materials import paste


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def become_someone_else(client: TestClient) -> None:
    client.cookies.clear()
    assert register(client, email="luis@example.com").status_code == 201


def assert_not_found(client: TestClient, method: str, material_id: str) -> None:
    response = client.request(method, f"/materials/{material_id}")
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_list_has_the_newest_first(client: TestClient, clock: FakeClock) -> None:
    for title in ["first", "second", "third"]:
        assert paste(client, "Hello", title=title).status_code == 201
        clock.advance(timedelta(minutes=1))

    response = client.get("/materials")

    assert response.status_code == 200
    assert [material["title"] for material in response.json()] == ["third", "second", "first"]
    assert set(response.json()[0]) == {
        "id",
        "title",
        "source",
        "chars",
        "truncated",
        "created_at",
    }


def test_list_only_has_own_materials(client: TestClient) -> None:
    assert paste(client, "Hello").status_code == 201

    become_someone_else(client)

    response = client.get("/materials")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_material_of_someone_else_is_404(client: TestClient, method: str) -> None:
    owner_session = dict(client.cookies)
    material_id = paste(client, "Hello").json()["id"]

    become_someone_else(client)
    assert_not_found(client, method, material_id)

    client.cookies.clear()
    client.cookies.update(owner_session)
    assert client.get(f"/materials/{material_id}").status_code == 200


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_missing_material_is_404(client: TestClient, method: str) -> None:
    assert_not_found(client, method, str(uuid4()))


def test_delete_removes_the_material_and_its_sections(client: TestClient, database: Engine) -> None:
    material_id = paste(client, "Hello").json()["id"]
    kept_id = paste(client, "Other").json()["id"]

    assert client.delete(f"/materials/{material_id}").status_code == 204

    assert_not_found(client, "GET", material_id)
    with database.connect() as connection:
        owners = connection.scalars(text("SELECT material_id::text FROM sections")).all()
    assert owners == [kept_id]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/materials"),
        ("POST", "/materials"),
        ("GET", f"/materials/{uuid4()}"),
        ("DELETE", f"/materials/{uuid4()}"),
    ],
)
def test_every_endpoint_needs_a_session(client: TestClient, method: str, path: str) -> None:
    client.cookies.clear()

    response = client.request(method, path)

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"
