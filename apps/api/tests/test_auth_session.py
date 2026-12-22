from datetime import timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.accounts import COOKIE, EMAIL, register
from tests.conftest import REQUIRED_ENV, FakeClock


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def assert_unauthorized(client: TestClient) -> None:
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def replace_token(client: TestClient, token: str) -> None:
    client.cookies.clear()
    client.cookies.set(COOKIE, token)


def test_me_returns_the_user_without_the_password_hash(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "email", "name", "created_at"}
    assert body["email"] == EMAIL


def test_me_without_cookie_is_401(client: TestClient) -> None:
    client.cookies.clear()

    assert_unauthorized(client)


def test_me_with_an_expired_token_is_401(client: TestClient, clock: FakeClock) -> None:
    token = client.cookies[COOKIE]
    clock.advance(timedelta(days=7))
    replace_token(client, token)

    assert_unauthorized(client)


def test_me_with_a_token_signed_with_another_secret_is_401(client: TestClient) -> None:
    claims = jwt.decode(client.cookies[COOKIE], options={"verify_signature": False})
    replace_token(client, jwt.encode(claims, "another-secret-of-at-least-32-bytes!", "HS256"))

    assert_unauthorized(client)


def test_me_with_an_unsigned_token_is_401(client: TestClient) -> None:
    claims = jwt.decode(client.cookies[COOKIE], options={"verify_signature": False})
    replace_token(client, jwt.encode(claims, None, "none"))

    assert_unauthorized(client)


@pytest.mark.parametrize("claims", [{}, {"sub": "not-a-uuid", "exp": 4102444800}])
def test_me_with_a_signed_token_with_unusable_claims_is_401(
    client: TestClient, claims: dict[str, str | int]
) -> None:
    replace_token(client, jwt.encode(claims, REQUIRED_ENV["JWT_SECRET"], "HS256"))

    assert_unauthorized(client)


def test_me_of_a_deleted_user_is_401(client: TestClient, database: Engine) -> None:
    with database.begin() as connection:
        connection.execute(text("DELETE FROM users"))

    assert_unauthorized(client)


def test_session_is_reissued_when_less_than_three_days_remain(
    client: TestClient, clock: FakeClock
) -> None:
    clock.advance(timedelta(days=4, seconds=1))
    assert COOKIE in client.get("/auth/me").headers["set-cookie"]

    clock.advance(timedelta(days=6))

    assert client.get("/auth/me").status_code == 200


def test_session_is_not_reissued_while_three_days_or_more_remain(
    client: TestClient, clock: FakeClock
) -> None:
    clock.advance(timedelta(days=4))

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert "set-cookie" not in response.headers


def test_logout_ends_the_session(client: TestClient) -> None:
    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert COOKIE not in client.cookies
    assert_unauthorized(client)


def test_logout_without_a_session_is_204(client: TestClient) -> None:
    client.cookies.clear()

    assert client.post("/auth/logout").status_code == 204
