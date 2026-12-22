from datetime import datetime

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.accounts import EMAIL, PASSWORD, register
from tests.conftest import FakeClock


def count_users(database: Engine) -> int:
    with database.connect() as connection:
        return connection.scalar(text("SELECT count(*) FROM users")) or 0


def test_register_creates_the_account(client: TestClient, clock: FakeClock) -> None:
    response = register(client, name="  Ana  ")

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "name", "created_at"}
    assert body["email"] == EMAIL
    assert body["name"] == "Ana"
    assert datetime.fromisoformat(body["created_at"]) == clock.now


def test_register_signs_the_person_in(client: TestClient) -> None:
    register(client)

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


@pytest.mark.parametrize("repeated", [EMAIL, "ANA@Example.com", f"  {EMAIL} "])
def test_repeated_email_is_409(client: TestClient, database: Engine, repeated: str) -> None:
    assert register(client).status_code == 201
    client.cookies.clear()

    response = register(client, email=repeated)

    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"
    assert "set-cookie" not in response.headers
    assert count_users(database) == 1


def test_password_of_ten_characters_is_accepted(client: TestClient) -> None:
    assert register(client, password="a" * 10).status_code == 201


@pytest.mark.parametrize(
    "invalid",
    [
        pytest.param({"password": "short-pw9"}, id="password of 9 characters"),
        pytest.param({"password": "a" * 129}, id="password of 129 characters"),
        pytest.param({"email": "not-an-email"}, id="malformed email"),
        pytest.param({"name": "   "}, id="blank name"),
        pytest.param({"name": "a" * 101}, id="name of 101 characters"),
        pytest.param({"name": "A\x00na"}, id="name with a null character"),
        pytest.param({"name": None}, id="missing name"),
    ],
)
def test_invalid_input_is_422(
    client: TestClient, database: Engine, invalid: dict[str, str | None]
) -> None:
    response = register(client, **invalid)

    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"code", "message"}
    assert body["code"] == "INVALID_INPUT"
    assert count_users(database) == 0


def test_invalid_input_does_not_echo_the_password(client: TestClient) -> None:
    response = register(client, password="short-pw9")

    assert response.status_code == 422
    assert "short-pw9" not in response.text


def test_password_is_stored_with_argon2(client: TestClient, database: Engine) -> None:
    assert register(client).status_code == 201

    with database.connect() as connection:
        stored = connection.scalar(text("SELECT password_hash FROM users"))

    assert isinstance(stored, str)
    assert stored.startswith("$argon2id$")
    assert PasswordHasher().verify(stored, PASSWORD)
