"""Examples made up by the model: only in the simple summary, apart, and never as the material."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.accounts import register
from tests.fake_model import CITE_ENERGY, INVENTED, ITEMS, FakeModel, item, review
from tests.generations import new_material, request_summary, result

MADE_UP: dict[str, Any] = {"topic": 3, "text": "A runner breathes faster."}


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def simple(client: TestClient) -> dict[str, Any]:
    return result(client, request_summary(client, new_material(client), "simple"))


def answer(model: FakeModel, *topics: dict[str, Any], **examples: Any) -> None:
    body = {"topics": list(topics) or ITEMS, "example": None, "ai_example": MADE_UP} | examples
    model.answer("SimpleSummary", body)


def kinds(done: dict[str, Any]) -> list[str]:
    return [block["kind"] for block in done["content"]["blocks"]]


def test_a_made_up_example_has_its_own_kind_and_no_quotes(
    client: TestClient, model: FakeModel
) -> None:
    answer(model)

    done = simple(client)

    assert kinds(done) == ["topic", "topic", "topic", "ai_example"]
    last = done["content"]["blocks"][-1]
    assert (last["body_md"], last["citations"], last["heading"]) == (MADE_UP["text"], [], None)


def test_the_example_of_the_material_goes_first(client: TestClient, model: FakeModel) -> None:
    answer(model, example=item(3, CITE_ENERGY, text="Muscles have many."))

    assert kinds(simple(client)) == ["topic", "topic", "topic", "example"]


def test_an_invented_example_cannot_pass_as_one_of_the_material(
    client: TestClient, model: FakeModel
) -> None:
    answer(model, *ITEMS, item(1, ITEMS[0]["citations"][0]), example=item(1, INVENTED))

    assert "example" not in kinds(simple(client))


@pytest.mark.parametrize(
    "verdict",
    [
        {"illustrates": False, "contradicts": False, "adds_concepts": False},
        {"illustrates": True, "contradicts": True, "adds_concepts": False},
        {"illustrates": True, "contradicts": False, "adds_concepts": True},
        None,
    ],
)
def test_an_example_that_does_not_pass_its_review_is_left_out(
    client: TestClient,
    model: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
    verdict: dict[str, bool] | None,
) -> None:
    answer(model)
    monkeypatch.setattr(
        "tests.fake_model.review", lambda content, *_: review(content) | {"example": verdict}
    )

    done = simple(client)

    # The rest of the summary does not depend on it.
    assert done["status"] == "ready"
    assert kinds(done) == ["topic", "topic", "topic"]
    assert model.called("SimpleSummary") == 1


def test_it_is_reviewed_as_an_example_and_not_as_a_statement_of_the_material(
    client: TestClient, model: FakeModel
) -> None:
    answer(model)

    simple(client)

    content = model.calls[-1].content
    assert MADE_UP["text"] in content
    assert f">{MADE_UP['text']}</statement>" not in content


def test_a_made_up_example_does_not_cover_a_topic(client: TestClient, model: FakeModel) -> None:
    answer(model, *ITEMS[:2])

    assert simple(client)["content"]["missing_topics"] == ["Energy"]


@pytest.mark.parametrize("style", ["brief", "detailed", "study_guide"])
def test_the_other_styles_never_ask_for_one(
    client: TestClient, model: FakeModel, style: str
) -> None:
    done = result(client, request_summary(client, new_material(client), style))

    assert "ai_example" not in kinds(done)
    [call] = [call for call in model.calls if call.schema not in ("Outline", "Review")]
    assert "ai_example" not in call.instructions
