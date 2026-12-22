from datetime import timedelta
from http.cookies import SimpleCookie

import pytest
from fastapi.testclient import TestClient

from tests.accounts import COOKIE, EMAIL, PASSWORD, login, register
from tests.conftest import FakeClock

WRONG = "wrong password"
SEVEN_DAYS = 7 * 24 * 60 * 60


@pytest.fixture(autouse=True)
def account(client: TestClient) -> None:
    assert register(client).status_code == 201
    client.cookies.clear()


def fail_logins(client: TestClient, times: int, email: str = EMAIL) -> None:
    for _ in range(times):
        assert login(client, email=email, password=WRONG).status_code == 401


def test_login_sets_a_protected_session_cookie(client: TestClient) -> None:
    response = login(client)

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL
    cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE]
    assert cookie["httponly"] is True
    assert cookie["secure"] is True
    assert cookie["samesite"].lower() == "lax"
    assert cookie["path"] == "/"
    assert cookie["max-age"] == str(SEVEN_DAYS)
    assert client.get("/auth/me").status_code == 200


def test_login_ignores_email_case_and_outer_spaces(client: TestClient) -> None:
    assert login(client, email="  ANA@example.COM ").status_code == 200


def test_failed_login_does_not_reveal_whether_the_email_exists(client: TestClient) -> None:
    wrong_password = login(client, password=WRONG)
    unknown_email = login(client, email="nobody@example.com", password=WRONG)

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert wrong_password.json()["code"] == "UNAUTHORIZED"
    assert "set-cookie" not in wrong_password.headers


def test_email_with_a_null_character_is_422(client: TestClient) -> None:
    response = login(client, email="ana\x00@example.com")

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_INPUT"


def test_sixth_attempt_within_a_minute_is_429_even_with_the_right_password(
    client: TestClient, clock: FakeClock
) -> None:
    fail_logins(client, 1)
    clock.advance(timedelta(seconds=20))
    fail_logins(client, 4)

    response = login(client)

    assert response.status_code == 429
    body = response.json()
    assert body["code"] == "RATE_LIMITED"
    assert body["retryAfter"] == 40
    assert "set-cookie" not in response.headers


def test_limit_also_applies_to_unknown_emails(client: TestClient) -> None:
    fail_logins(client, 5, email="nobody@example.com")

    assert login(client, email="nobody@example.com", password=WRONG).status_code == 429


def test_limit_counts_every_spelling_of_an_email_together(client: TestClient) -> None:
    fail_logins(client, 3)
    fail_logins(client, 2, email=EMAIL.upper())

    assert login(client).status_code == 429


def test_limit_of_one_email_does_not_affect_another(client: TestClient) -> None:
    fail_logins(client, 5, email="nobody@example.com")

    assert login(client).status_code == 200


def test_login_works_again_after_the_minute(client: TestClient, clock: FakeClock) -> None:
    fail_logins(client, 5)
    assert login(client).status_code == 429

    clock.advance(timedelta(seconds=60))

    assert login(client).status_code == 200


def test_successful_login_clears_the_failed_attempts(client: TestClient) -> None:
    fail_logins(client, 4)
    assert login(client).status_code == 200

    fail_logins(client, 4)

    assert login(client, password=PASSWORD).status_code == 200
