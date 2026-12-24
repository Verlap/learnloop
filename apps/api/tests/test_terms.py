"""The simple summary explains its difficult words, and says which explanations are its own."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.content import SimpleSummary
from tests.accounts import register
from tests.fake_model import CITE_CELL, CITE_ENERGY, CITE_NUCLEUS, INVENTED, ITEMS, FakeModel, item
from tests.generations import new_material, request_summary, result

TOPICS = [item(1, CITE_CELL, text="Mitosis makes new cells."), *ITEMS[1:]]


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def term(word: str, *citations: dict[str, Any], topic: int = 1, **extra: Any) -> dict[str, Any]:
    return {
        "topic": topic,
        "term": word,
        "explanation": "A cell becomes two.",
        "citations": list(citations),
    } | extra


def simple(client: TestClient, model: FakeModel, *terms: dict[str, Any]) -> dict[str, Any]:
    model.answer("SimpleSummary", {"topics": TOPICS, "example": None, "terms": list(terms)})
    done = result(client, request_summary(client, new_material(client), "simple"))
    assert done["status"] == "ready"
    content: dict[str, Any] = done["content"]
    return content


def terms_of(content: dict[str, Any]) -> list[tuple[str, str, int]]:
    return [
        (block["heading"], block["body_md"], len(block["citations"]))
        for block in content["blocks"]
        if block["kind"] == "term"
    ]


def test_a_term_explained_by_the_material_keeps_its_quotes(
    client: TestClient, model: FakeModel
) -> None:
    content = simple(client, model, term("Mitosis", CITE_CELL))

    assert terms_of(content) == [("Mitosis", "A cell becomes two.", 1)]


@pytest.mark.parametrize(
    ("citations", "verdict"),
    [
        pytest.param([], {}, id="no quote"),
        pytest.param([INVENTED], {}, id="invented quote"),
        pytest.param([CITE_CELL], {"in_material": False}, id="the quote does not say it"),
    ],
)
def test_an_explanation_that_is_not_in_the_material_has_no_quotes(
    client: TestClient, model: FakeModel, citations: list[Any], verdict: dict[str, bool]
) -> None:
    model.term_verdicts = {"Mitosis": verdict}

    content = simple(client, model, term("Mitosis", *citations))

    assert terms_of(content) == [("Mitosis", "A cell becomes two.", 0)]
    assert model.called("SimpleSummary") == 1


@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(term("Meiosis"), id="a word that is not in the summary"),
        pytest.param(term("Mito"), id="a piece of a word"),
        pytest.param(term("  "), id="no word"),
        pytest.param(term("cells", explanation=" "), id="no explanation"),
        pytest.param(term("cells", topic=9), id="missing topic"),
    ],
)
def test_terms_that_cannot_be_used_are_left_out(
    client: TestClient, model: FakeModel, bad: dict[str, Any]
) -> None:
    content = simple(client, model, bad, term("Mitosis"))

    assert [word for word, _, _ in terms_of(content)] == ["Mitosis"]


def test_a_wrong_explanation_is_left_out(client: TestClient, model: FakeModel) -> None:
    model.term_verdicts = {"Mitosis": {"correct": False}}

    content = simple(client, model, term("Mitosis", CITE_CELL))

    assert terms_of(content) == []
    assert len(content["blocks"]) == 3


def test_each_term_is_explained_once(client: TestClient, model: FakeModel) -> None:
    content = simple(client, model, term("Mitosis"), term("mitosis", CITE_CELL))

    assert [word for word, _, _ in terms_of(content)] == ["Mitosis"]


def test_a_term_whose_text_is_removed_is_left_out(client: TestClient, model: FakeModel) -> None:
    topics = [
        *ITEMS,
        item(1, CITE_CELL, text="More."),
        item(2, CITE_NUCLEUS, text="Mitosis came from Mars."),
    ]
    model.unsupported = ["Mitosis came from Mars."]
    model.answer("SimpleSummary", {"topics": topics, "example": None, "terms": [term("Mitosis")]})

    done = result(client, request_summary(client, new_material(client), "simple"))

    assert terms_of(done["content"]) == []


def test_a_term_does_not_cover_a_topic(client: TestClient, model: FakeModel) -> None:
    body = {"topics": TOPICS[:2], "example": None, "terms": [term("Mitosis", topic=3)]}
    model.answer("SimpleSummary", body)

    done = result(client, request_summary(client, new_material(client), "simple"))

    assert done["content"]["missing_topics"] == ["Energy"]


def test_the_terms_are_reviewed_in_the_same_call_and_not_as_statements(
    client: TestClient, model: FakeModel
) -> None:
    simple(client, model, term("Mitosis"))

    assert len(model.calls) == 4  # the topics and the summary, each with its review
    last = model.calls[-1]
    assert "<word>Mitosis</word>" in last.content
    assert "A cell becomes two.</statement>" not in last.content
    assert "Mitosis" not in last.instructions


def test_the_model_has_to_give_the_terms() -> None:
    assert "terms" in SimpleSummary.model_json_schema()["required"]


@pytest.mark.parametrize("style", ["brief", "detailed", "study_guide"])
def test_the_other_styles_do_not_ask_for_terms(
    client: TestClient, model: FakeModel, style: str
) -> None:
    request_summary(client, new_material(client), style)

    assert "`terms`" not in model.calls[-2].instructions
    assert "<term " not in model.calls[-1].content


# What the writer forgot to explain


def added(word: str, explanation: str = "A new cell.") -> dict[str, str]:
    return {"term": word, "explanation": explanation}


def test_the_review_explains_the_words_that_were_forgotten(
    client: TestClient, model: FakeModel
) -> None:
    model.added_terms = [added("cells")]

    content = simple(client, model, term("Mitosis", CITE_CELL))

    # Nobody checks its quotes: it is announced as an explanation of the AI.
    assert terms_of(content) == [("Mitosis", "A cell becomes two.", 1), ("cells", "A new cell.", 0)]
    assert len(model.calls) == 4


def test_the_review_can_replace_an_explanation_that_it_rejects(
    client: TestClient, model: FakeModel
) -> None:
    model.term_verdicts = {"Mitosis": {"correct": False}}
    model.added_terms = [added("mitosis", "How a cell becomes two.")]

    content = simple(client, model, term("Mitosis", CITE_CELL))

    assert terms_of(content) == [("mitosis", "How a cell becomes two.", 0)]


def test_a_good_explanation_is_not_replaced(client: TestClient, model: FakeModel) -> None:
    model.added_terms = [added("mitosis", "Another one.")]

    content = simple(client, model, term("Mitosis", CITE_CELL))

    assert terms_of(content) == [("Mitosis", "A cell becomes two.", 1)]


@pytest.mark.parametrize("bad", [added("Meiosis"), added(" "), added("cells", " ")], ids=str)
def test_added_words_that_cannot_be_used_are_left_out(
    client: TestClient, model: FakeModel, bad: dict[str, str]
) -> None:
    model.added_terms = [bad]

    assert terms_of(simple(client, model)) == []


def test_an_added_word_belongs_to_the_topic_where_it_appears(
    client: TestClient, model: FakeModel
) -> None:
    topics = [*ITEMS[:2], item(3, CITE_ENERGY, text="Muscles use glucose.")]
    model.answer("SimpleSummary", {"topics": topics, "example": None, "terms": []})
    model.added_terms = [added("glucose")]

    done = result(client, request_summary(client, new_material(client), "simple"))

    [energy, glucose] = done["content"]["blocks"][2:]
    assert glucose["kind"] == "term"
    assert glucose["topic_id"] == energy["topic_id"]


@pytest.mark.parametrize("style", ["brief", "detailed", "study_guide"])
def test_the_review_of_the_other_styles_does_not_explain_words(
    client: TestClient, model: FakeModel, style: str
) -> None:
    model.added_terms = [added("About")]

    done = result(client, request_summary(client, new_material(client), style))

    assert terms_of(done["content"]) == []
    assert "`added_terms`" not in model.calls[-1].instructions


def test_the_review_looks_for_forgotten_words_even_without_any_term(
    client: TestClient, model: FakeModel
) -> None:
    simple(client, model)

    assert "`added_terms`" in model.calls[-1].instructions
