from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.llm import ModelError
from app.main import create_app
from tests.accounts import register
from tests.conftest import FakeClock
from tests.fake_model import FakeModel
from tests.generations import STYLES, material, new_material, request_summary, result


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def leave_pending(database: Engine) -> None:
    """As if the API had stopped in the middle of the work."""
    with database.begin() as connection:
        connection.execute(text("UPDATE generations SET status = 'pending', error_code = NULL"))


# From pending to ready


def test_generation_starts_pending_and_ends_ready(client: TestClient) -> None:
    material_id = new_material(client)

    requested = request_summary(client, material_id)

    assert requested.status_code == 202
    body = requested.json()
    assert body["status"] == "pending"
    assert (body["kind"], body["options"]) == ("summary", {"style": "brief"})
    assert (body["material_id"], body["error_code"]) == (material_id, None)
    done = result(client, requested)
    assert (done["status"], done["error_code"]) == ("ready", None)
    assert len(done["content"]["blocks"]) == 3


def test_each_style_has_its_own_prompt_and_schema(client: TestClient, model: FakeModel) -> None:
    material_id = new_material(client)

    for style in STYLES:
        assert result(client, request_summary(client, material_id, style))["status"] == "ready"

    summaries = [call for call in model.calls if call.schema not in ("Outline", "Review")]
    assert len({call.schema for call in summaries}) == 4
    assert len({call.instructions for call in summaries}) == 4


@pytest.mark.parametrize(
    ("style", "kinds"),
    [
        ("brief", ["idea", "idea", "idea"]),
        ("detailed", ["topic", "topic", "topic"]),
        ("simple", ["topic", "topic", "topic", "example"]),
        ("study_guide", ["concept", "concept", "question"]),
    ],
)
def test_content_of_each_style(client: TestClient, style: str, kinds: list[str]) -> None:
    done = result(client, request_summary(client, new_material(client), style))

    blocks = done["content"]["blocks"]
    assert [block["kind"] for block in blocks] == kinds
    headings = {
        "brief": None,
        "detailed": "The cell",
        "simple": "The cell",
        "study_guide": "Cell",
    }
    assert blocks[0]["heading"] == headings[style]


def test_detail_lists_the_generations_of_the_material(client: TestClient, clock: FakeClock) -> None:
    material_id = new_material(client)
    assert material(client, material_id)["generations"] == []
    first = request_summary(client, material_id, "brief").json()["id"]
    clock.advance(timedelta(minutes=1))
    second = request_summary(client, material_id, "simple").json()["id"]

    listed = material(client, material_id)["generations"]

    assert [generation["id"] for generation in listed] == [second, first]
    assert listed[0]["status"] == "ready"
    assert "content" not in listed[0]


# Asking for the same


def test_same_options_give_the_existing_generation(client: TestClient, model: FakeModel) -> None:
    material_id = new_material(client)
    first = request_summary(client, material_id).json()["id"]
    calls = len(model.calls)

    again = request_summary(client, material_id)

    assert again.status_code == 200
    assert (again.json()["id"], again.json()["status"]) == (first, "ready")
    assert len(model.calls) == calls


def test_regenerating_makes_a_new_one_and_keeps_the_previous(client: TestClient) -> None:
    material_id = new_material(client)
    first = request_summary(client, material_id).json()["id"]

    second = result(client, request_summary(client, material_id, regenerate=True))

    assert second["id"] != first
    assert client.get(f"/generations/{first}").json()["status"] == "ready"
    assert len(material(client, material_id)["generations"]) == 2


def test_regenerating_what_is_still_pending_does_not_repeat_it(
    client: TestClient, database: Engine
) -> None:
    material_id = new_material(client)
    first = request_summary(client, material_id).json()["id"]
    leave_pending(database)

    again = request_summary(client, material_id, regenerate=True)

    assert (again.status_code, again.json()["id"]) == (200, first)


# When the model fails


@pytest.mark.parametrize("schema", ["Outline", "BriefSummary"])
def test_one_failure_of_the_model_is_retried(
    client: TestClient, model: FakeModel, schema: str
) -> None:
    model.answer(schema, ModelError("Timeout"))

    done = result(client, request_summary(client, new_material(client)))

    assert done["status"] == "ready"
    assert model.called(schema) == 2


@pytest.mark.parametrize("schema", ["Outline", "BriefSummary"])
def test_two_failures_end_in_failed(client: TestClient, model: FakeModel, schema: str) -> None:
    model.answer(schema, ModelError("Timeout"), ModelError("Timeout"))

    done = result(client, request_summary(client, new_material(client)))

    assert (done["status"], done["error_code"]) == ("failed", "GENERATION_FAILED")
    assert done["content"] is None
    assert model.called(schema) == 2


def test_an_unexpected_error_does_not_leave_it_pending(
    client: TestClient, model: FakeModel
) -> None:
    model.answer("BriefSummary", RuntimeError("Bug"))

    done = result(client, request_summary(client, new_material(client)))

    assert (done["status"], done["error_code"]) == ("failed", "GENERATION_FAILED")


def test_a_failed_generation_can_be_asked_again(client: TestClient, model: FakeModel) -> None:
    material_id = new_material(client)
    model.answer("BriefSummary", ModelError("a"), ModelError("b"))
    failed = result(client, request_summary(client, material_id))

    again = result(client, request_summary(client, material_id))

    assert again["id"] != failed["id"]
    assert again["status"] == "ready"


# When the API restarts


@pytest.mark.parametrize(("minutes", "status"), [(4, "pending"), (6, "failed")])
def test_starting_the_api_fails_what_was_pending_over_5_minutes(
    client: TestClient, database: Engine, clock: FakeClock, minutes: int, status: str
) -> None:
    request_summary(client, new_material(client))
    leave_pending(database)
    clock.advance(timedelta(minutes=minutes))

    with TestClient(create_app(clock=clock, model=FakeModel())), database.connect() as connection:
        stored = connection.execute(text("SELECT status, error_code FROM generations")).one()

    assert stored.status == status
    assert stored.error_code == ("GENERATION_FAILED" if status == "failed" else None)


def test_a_lost_generation_also_fails_without_another_restart(
    client: TestClient, database: Engine, clock: FakeClock
) -> None:
    material_id = new_material(client)
    lost = request_summary(client, material_id).json()["id"]
    leave_pending(database)
    clock.advance(timedelta(minutes=6))

    assert client.get(f"/generations/{lost}").json()["status"] == "failed"
    assert result(client, request_summary(client, material_id))["id"] != lost


# Daily limit


def use_up_the_limit(client: TestClient, material_id: str) -> None:
    for _ in range(10):
        assert request_summary(client, material_id, regenerate=True).status_code == 202


def test_generation_number_11_of_the_day_is_429(client: TestClient, clock: FakeClock) -> None:
    material_id = new_material(client)
    assert request_summary(client, material_id).status_code == 202
    clock.advance(timedelta(hours=5))
    for _ in range(9):
        assert request_summary(client, material_id, regenerate=True).status_code == 202

    response = request_summary(client, material_id, regenerate=True)

    assert response.status_code == 429
    assert response.json()["code"] == "RATE_LIMITED"
    assert response.json()["retryAfter"] == 19 * 60 * 60
    clock.advance(timedelta(hours=19))
    assert request_summary(client, material_id, regenerate=True).status_code == 202


def test_what_already_exists_is_given_even_at_the_limit(client: TestClient) -> None:
    material_id = new_material(client)
    use_up_the_limit(client, material_id)

    assert request_summary(client, material_id).status_code == 200


def test_deleting_the_material_does_not_give_generations_back(client: TestClient) -> None:
    material_id = new_material(client)
    use_up_the_limit(client, material_id)
    assert client.delete(f"/materials/{material_id}").status_code == 204

    assert request_summary(client, new_material(client)).status_code == 429


def test_the_limit_is_per_person(client: TestClient) -> None:
    use_up_the_limit(client, new_material(client))
    client.cookies.clear()
    assert register(client, email="luis@example.com").status_code == 201

    assert request_summary(client, new_material(client)).status_code == 202


# Access


def test_generations_of_someone_else_are_404(client: TestClient) -> None:
    material_id = new_material(client)
    generation_id = request_summary(client, material_id).json()["id"]
    client.cookies.clear()
    assert register(client, email="luis@example.com").status_code == 201

    responses = [
        client.get(f"/generations/{generation_id}"),
        client.get(f"/generations/{uuid4()}"),
        request_summary(client, material_id),
    ]

    assert [response.status_code for response in responses] == [404, 404, 404]
    assert {response.json()["code"] for response in responses} == {"NOT_FOUND"}


def test_generations_need_a_session(client: TestClient) -> None:
    material_id = new_material(client)
    generation_id = request_summary(client, material_id).json()["id"]
    client.cookies.clear()

    assert client.get(f"/generations/{generation_id}").status_code == 401
    assert request_summary(client, material_id).status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "summary", "options": {"style": "poem"}},
        {"kind": "summary", "options": {}},
        {"kind": "song", "options": {"style": "brief"}},
    ],
)
def test_unknown_options_are_invalid_input(client: TestClient, body: dict[str, object]) -> None:
    response = client.post(f"/materials/{new_material(client)}/generations", json=body)

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_INPUT"


def test_deleting_a_material_deletes_all_that_hangs_from_it(
    client: TestClient, database: Engine
) -> None:
    material_id = new_material(client)
    generation_id = request_summary(client, material_id).json()["id"]

    assert client.delete(f"/materials/{material_id}").status_code == 204

    assert client.get(f"/generations/{generation_id}").status_code == 404
    with database.connect() as connection:
        for table in ["generations", "summaries", "topics", "topic_sections"]:
            assert connection.scalar(text(f"SELECT count(*) FROM {table}")) == 0  # noqa: S608
