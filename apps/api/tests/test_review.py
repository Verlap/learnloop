"""A second look removes what the material does not say, even next to a real quote."""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.llm import ModelError
from tests.accounts import register
from tests.fake_model import CITE_CELL, CITE_ENERGY, CITE_NUCLEUS, ITEMS, FakeModel, item
from tests.generations import material, new_material, request_summary, result


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def summary_of(client: TestClient, material_id: str | None = None) -> dict[str, Any]:
    return result(client, request_summary(client, material_id or new_material(client)))


def bodies(done: dict[str, Any]) -> list[str]:
    return [block["body_md"] for block in done["content"]["blocks"]]


def test_only_the_sentence_without_support_is_removed(client: TestClient, model: FakeModel) -> None:
    text = "Cells are alive. They came from Mars. They **divide**."
    model.answer("BriefSummary", {"ideas": [item(1, CITE_CELL, text=text), *ITEMS[1:]]})
    model.unsupported = ["They came from Mars."]

    done = summary_of(client)

    assert done["status"] == "ready"
    assert bodies(done) == ["Cells are alive. They **divide**.", "About 2", "About 3"]


def test_removing_from_a_list_keeps_the_other_items(client: TestClient, model: FakeModel) -> None:
    text = "Cells:\n\n- They live.\n- They fly.\n- They grow. They sing."
    model.answer("BriefSummary", {"ideas": [item(1, CITE_CELL, text=text), *ITEMS[1:]]})
    model.unsupported = ["They fly.", "They sing."]

    assert bodies(summary_of(client))[0] == "Cells:\n\n- They live.\n- They grow."


def test_a_part_without_any_support_disappears_and_its_topic_is_named(
    client: TestClient, model: FakeModel
) -> None:
    ideas = [
        item(1, CITE_CELL, text="One."),
        item(1, CITE_CELL, text="Two."),
        item(3, CITE_ENERGY, text="Three."),
        item(3, CITE_ENERGY, text="Four."),
        item(2, CITE_NUCLEUS, text="Invented."),
    ]
    model.answer("BriefSummary", {"ideas": ideas})
    model.unsupported = ["Invented."]

    done = summary_of(client)

    assert bodies(done) == ["One.", "Two.", "Three.", "Four."]
    assert done["content"]["missing_topics"] == ["The nucleus"]


def test_too_little_support_is_written_again_knowing_what_was_wrong(
    client: TestClient, model: FakeModel
) -> None:
    model.answer("BriefSummary", {"ideas": [item(1, CITE_CELL, text="From Mars."), *ITEMS[1:]]})
    model.unsupported = ["From Mars."]

    done = summary_of(client)

    assert bodies(done) == ["About 1", "About 2", "About 3"]
    first, second = [call for call in model.calls if call.schema == "BriefSummary"]
    assert "From Mars." not in first.content
    assert "From Mars." in second.content
    assert "From Mars." not in second.instructions


def test_too_little_support_twice_fails(client: TestClient, model: FakeModel) -> None:
    model.unsupported = ["About 1"]

    done = summary_of(client)

    assert (done["status"], done["error_code"]) == ("failed", "GENERATION_FAILED")
    assert model.called("BriefSummary") == 2


def test_a_main_idea_without_support_becomes_its_quote(
    client: TestClient, model: FakeModel
) -> None:
    model.unsupported = ["Cells are the basis of life."]
    material_id = new_material(client)

    assert summary_of(client, material_id)["status"] == "ready"

    assert material(client, material_id)["main_idea"]["text"] == CITE_CELL["quote"]


def test_nothing_is_shown_without_a_review(client: TestClient, model: FakeModel) -> None:
    material_id = new_material(client)
    request_summary(client, material_id, "simple")  # the outline is already reviewed
    model.answer("Review", ModelError("Busy"), ModelError("Busy"))

    done = summary_of(client, material_id)

    assert (done["status"], done["content"]) == ("failed", None)
    assert model.called("BriefSummary") == 1


def test_an_incomplete_review_is_repeated(client: TestClient, model: FakeModel) -> None:
    material_id = new_material(client)
    request_summary(client, material_id, "simple")
    before = model.called("Review")
    model.answer("Review", {"verdicts": [{"statement": 1, "added": "", "supported": True}]})

    assert summary_of(client, material_id)["status"] == "ready"

    assert model.called("Review") == before + 2


def test_the_review_sees_the_material_and_the_statements_apart_from_its_instructions(
    client: TestClient, model: FakeModel
) -> None:
    summary_of(client)

    last = model.calls[-1]
    assert last.schema == "Review"
    assert "The nucleus stores the genetic material." in last.content
    for text in ["About 1", "About 2", "About 3"]:
        assert re.search(rf'<statement number="\d+">{text}</statement>', last.content)
        assert text not in last.instructions


def test_the_review_reads_each_text_next_to_its_term_or_question(
    client: TestClient, model: FakeModel
) -> None:
    request_summary(client, new_material(client), "study_guide")

    call = [call for call in model.calls if call.schema == "Review"][-1]
    parts = re.findall(
        r'<part>\n<about>(.*?)</about>\n<statement number="\d+">(.*?)</statement>\n</part>',
        call.content,
    )
    assert parts == [
        ("Cell", "Unit of life"),
        ("Nucleus", "Stores genes"),
        ("What do they release?", "Energy"),
    ]
    assert "<about>" in call.instructions


def test_the_review_of_a_text_without_heading_has_nothing_to_read_it_with(
    client: TestClient, model: FakeModel
) -> None:
    request_summary(client, new_material(client))

    for call in model.calls:
        assert "<about>" not in call.content
