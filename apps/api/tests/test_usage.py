"""The daily limits count calls to the model: 60 per person and 300 in all."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.llm import ModelError
from app.main import create_app
from tests.accounts import register
from tests.conftest import FakeClock
from tests.fake_model import FakeModel
from tests.generations import new_material, request_summary, result


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def remaining(client: TestClient) -> int:
    response = client.get("/usage")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"limit", "remaining"}
    assert body["limit"] == 60
    left: int = body["remaining"]
    return left


def use_up(client: TestClient, material_id: str) -> None:
    """4 calls for the first generation of a material and 2 for each of the others."""
    for _ in range(29):
        assert request_summary(client, material_id, regenerate=True).status_code == 202
    assert remaining(client) == 0


def test_what_is_left_goes_down_with_each_call(client: TestClient, model: FakeModel) -> None:
    assert remaining(client) == 60
    material_id = new_material(client)

    request_summary(client, material_id)
    assert (len(model.calls), remaining(client)) == (4, 56)

    request_summary(client, material_id, "simple")
    assert (len(model.calls), remaining(client)) == (6, 54)


def test_retries_count_too(client: TestClient, model: FakeModel) -> None:
    model.answer("BriefSummary", ModelError("Failed"))

    request_summary(client, new_material(client))

    assert (len(model.calls), remaining(client)) == (5, 55)


def test_a_failure_only_counts_the_calls_it_made(client: TestClient, model: FakeModel) -> None:
    model.answer("Outline", ModelError("a"), ModelError("b"))

    assert result(client, request_summary(client, new_material(client)))["status"] == "failed"

    assert remaining(client) == 58


def test_without_enough_calls_left_it_is_429(client: TestClient, clock: FakeClock) -> None:
    material_id = new_material(client)
    assert request_summary(client, material_id).status_code == 202
    clock.advance(timedelta(hours=5))
    for _ in range(28):
        assert request_summary(client, material_id, regenerate=True).status_code == 202

    response = request_summary(client, material_id, regenerate=True)

    assert response.status_code == 429
    assert response.json()["code"] == "RATE_LIMITED"
    assert response.json()["retryAfter"] == 19 * 60 * 60
    clock.advance(timedelta(hours=19))
    assert request_summary(client, material_id, regenerate=True).status_code == 202


def test_retry_after_waits_for_enough_calls_and_not_just_for_one(
    client: TestClient, clock: FakeClock
) -> None:
    material_id = new_material(client)
    for _ in range(29):
        assert request_summary(client, material_id, regenerate=True).status_code == 202
        clock.advance(timedelta(minutes=30))

    # A new material needs 4 calls: the first generation gives them back, 24 hours after it.
    response = request_summary(client, new_material(client))

    assert response.status_code == 429
    assert response.json()["retryAfter"] == 9.5 * 60 * 60


def test_what_already_exists_is_given_even_at_the_limit(client: TestClient) -> None:
    material_id = new_material(client)
    use_up(client, material_id)

    assert request_summary(client, material_id).status_code == 200


def test_deleting_the_material_does_not_give_calls_back(client: TestClient) -> None:
    material_id = new_material(client)
    use_up(client, material_id)
    assert client.delete(f"/materials/{material_id}").status_code == 204

    assert request_summary(client, new_material(client)).status_code == 429


def test_the_limit_is_per_person(client: TestClient) -> None:
    use_up(client, new_material(client))
    client.cookies.clear()
    assert register(client, email="luis@example.com").status_code == 201

    assert remaining(client) == 60
    assert request_summary(client, new_material(client)).status_code == 202


def test_the_whole_app_has_a_limit_that_new_accounts_do_not_avoid(
    client: TestClient, clock: FakeClock, monkeypatch: pytest.MonkeyPatch, database: Engine
) -> None:
    monkeypatch.setenv("AI_CALLS_TOTAL", "7")
    app = create_app(clock=clock, model=FakeModel())
    with TestClient(app, base_url="https://testserver") as small:
        assert register(small, email="a@example.com").status_code == 201
        assert request_summary(small, new_material(small)).status_code == 202
        small.cookies.clear()
        assert register(small, email="b@example.com").status_code == 201

        response = request_summary(small, new_material(small))

        assert response.status_code == 429
        assert response.json()["code"] == "DEMO_LIMIT_REACHED"
        assert response.json()["retryAfter"] == 24 * 60 * 60


def test_usage_needs_a_session(client: TestClient) -> None:
    client.cookies.clear()

    assert client.get("/usage").status_code == 401
