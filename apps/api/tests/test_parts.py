"""Long materials are worked on by parts, and what is missing is named down to the key points."""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.llm import ModelError
from tests.accounts import register
from tests.fake_model import CITE_CELL, CITE_NUCLEUS, ITEMS, OUTLINE, FakeModel, item
from tests.generations import material, new_material, request_summary, result

# Six sections of about 5,000 characters, one topic each: two topics fit in each part.
LONG = "\n\n".join(
    f"Subject {number} is explained here. " + "Filler. " * 620 for number in range(1, 7)
)


def cite(section: int) -> dict[str, Any]:
    return {"section": section, "quote": f"Subject {section} is explained here."}


def long_outline(_content: str) -> dict[str, Any]:
    return {
        "main_idea": {"text": "Six subjects.", "citations": [cite(1)]},
        "topics": [
            {
                "title": f"Subject {number}",
                "sections": [number],
                "citations": [cite(number)],
                "points": [{"title": f"Point {number}", "sections": [number]}],
            }
            for number in range(1, 7)
        ],
    }


def asked_topics(content: str) -> list[int]:
    return [int(number) for number in re.findall(r"^(\d+)\. Subject", content, re.MULTILINE)]


def guide(content: str) -> dict[str, Any]:
    return {
        "concepts": [
            item(number, cite(number), term=f"Term {number}", definition="Explained.")
            | {"points": [f"{number}.1"]}
            for number in asked_topics(content)
        ],
        "questions": [],
    }


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


@pytest.fixture
def long_model(model: FakeModel) -> FakeModel:
    model.respond |= {"Outline": long_outline, "StudyGuide": guide}
    return model


def with_points(*topics: list[str]) -> dict[str, Any]:
    """The usual outline, with these key points in each topic."""
    return OUTLINE | {
        "topics": [
            topic
            | {"points": [{"title": title, "sections": topic["sections"]} for title in points]}
            for topic, points in zip(OUTLINE["topics"], topics, strict=True)
        ]
    }


# By parts


def test_each_part_only_gets_the_sections_of_its_topics(
    client: TestClient, long_model: FakeModel
) -> None:
    done = result(client, request_summary(client, new_material(client, LONG), "study_guide"))

    calls = [call for call in long_model.calls if call.schema == "StudyGuide"]
    assert [asked_topics(call.content) for call in calls] == [[1, 2], [3, 4], [5, 6]]
    sections = [re.findall(r'<section number="(\d+)">', call.content) for call in calls]
    assert sections == [["1", "2"], ["3", "4"], ["5", "6"]]
    headings = [block["heading"] for block in done["content"]["blocks"]]
    assert headings == [f"Term {number}" for number in range(1, 7)]


def test_the_review_of_a_part_only_gets_its_sections(
    client: TestClient, long_model: FakeModel
) -> None:
    request_summary(client, new_material(client, LONG), "study_guide")

    reviews = [call for call in long_model.calls if call.schema == "Review"][1:]
    sections = [re.findall(r'<section number="(\d+)">', call.content) for call in reviews]
    assert sections == [["1", "2"], ["3", "4"], ["5", "6"]]


def test_the_brief_summary_is_always_a_single_part(
    client: TestClient, long_model: FakeModel
) -> None:
    long_model.answer("BriefSummary", {"ideas": [item(1, cite(1))]})

    request_summary(client, new_material(client, LONG))

    assert long_model.called("BriefSummary") == 1


def test_a_long_generation_counts_all_its_calls(client: TestClient, long_model: FakeModel) -> None:
    request_summary(client, new_material(client, LONG), "study_guide")

    assert len(long_model.calls) == 8
    assert client.get("/usage").json()["remaining"] == 22


def test_a_long_generation_does_not_start_without_enough_calls(
    client: TestClient, long_model: FakeModel
) -> None:
    short = new_material(client)
    long_model.respond.pop("Outline")
    for _ in range(12):
        assert request_summary(client, short, regenerate=True).status_code == 202
    assert client.get("/usage").json()["remaining"] == 4

    response = request_summary(client, new_material(client, LONG), "study_guide")

    assert response.status_code == 429


def test_a_part_that_fails_makes_the_whole_fail_when_too_much_is_lost(
    client: TestClient, long_model: FakeModel
) -> None:
    long_model.answer("StudyGuide", ModelError("a"), ModelError("b"))  # 1 of 3 parts

    done = result(client, request_summary(client, new_material(client, LONG), "study_guide"))

    assert done["status"] == "failed"


def test_one_part_of_many_can_be_lost_and_its_topics_are_named(
    client: TestClient, long_model: FakeModel
) -> None:
    def big_outline(content: str) -> dict[str, Any]:
        outline = long_outline(content)
        for topic in outline["topics"]:
            topic["points"] = []
        return outline

    # Each section fills a part by itself: 6 parts.
    text = "\n\n".join(f"Subject {n} is explained here. " + "Filler. " * 1250 for n in range(1, 7))
    long_model.respond["Outline"] = big_outline
    long_model.answer("StudyGuide", ModelError("a"), ModelError("b"))

    done = result(client, request_summary(client, new_material(client, text), "study_guide"))

    assert done["status"] == "ready"
    assert done["content"]["missing_topics"] == ["Subject 1"]


# Key points


def test_the_topics_show_their_key_points(client: TestClient, model: FakeModel) -> None:
    model.answer("Outline", with_points(["Membrane", "Division"], [], ["ATP"]))
    material_id = new_material(client)

    request_summary(client, material_id)

    topics = material(client, material_id)["topics"]
    assert [topic["points"] for topic in topics] == [["Membrane", "Division"], [], ["ATP"]]


def test_missing_points_are_named_in_their_topic(client: TestClient, model: FakeModel) -> None:
    model.answer("Outline", with_points(["Membrane", "Division"], ["Genes"], ["ATP"]))
    topics = [ITEMS[0] | {"points": ["1.1"]}, ITEMS[1] | {"points": ["2.1"]}]
    model.answer("DetailedSummary", {"topics": topics})

    content = result(client, request_summary(client, new_material(client), "detailed"))["content"]

    assert content["missing_points"] == [{"topic": "The cell", "points": ["Division"]}]
    # A topic that is missing as a whole is not repeated point by point.
    assert content["missing_topics"] == ["Energy"]


@pytest.mark.parametrize(
    "claimed",
    [
        pytest.param(["1.1", "2.1"], id="point of another topic"),
        pytest.param(["1.1", "1.9"], id="point that does not exist"),
        pytest.param(["1.1", "x"], id="not a point"),
    ],
)
def test_a_part_cannot_claim_points_that_are_not_its_own(
    client: TestClient, model: FakeModel, claimed: list[str]
) -> None:
    model.answer("Outline", with_points(["Membrane"], ["Genes"], []))
    topics = [ITEMS[0] | {"points": claimed}, ITEMS[1], ITEMS[2]]
    model.answer("DetailedSummary", {"topics": topics})

    content = result(client, request_summary(client, new_material(client), "detailed"))["content"]

    assert content["missing_points"] == [{"topic": "The nucleus", "points": ["Genes"]}]


def test_a_point_needs_a_quote_from_its_own_sections(client: TestClient, model: FakeModel) -> None:
    outline = with_points([], [], [])
    outline["topics"][0] |= {
        "sections": [1, 2],
        "points": [{"title": "Membrane", "sections": [1]}, {"title": "Genes", "sections": [2]}],
    }
    model.answer("Outline", outline)
    first = item(1, CITE_CELL) | {"points": ["1.1", "1.2"]}
    model.answer("DetailedSummary", {"topics": [first, *ITEMS[1:]]})
    material_id = new_material(client)

    content = result(client, request_summary(client, material_id, "detailed"))["content"]

    assert content["missing_points"] == [{"topic": "The cell", "points": ["Genes"]}]
    both = item(1, CITE_CELL, CITE_NUCLEUS) | {"points": ["1.1", "1.2"]}
    model.answer("DetailedSummary", {"topics": [both, *ITEMS[1:]]})
    again = request_summary(client, material_id, "detailed", regenerate=True)
    assert result(client, again)["content"]["missing_points"] == []


@pytest.mark.parametrize("style", ["brief", "simple"])
def test_short_styles_only_answer_for_whole_topics(
    client: TestClient, model: FakeModel, style: str
) -> None:
    model.answer("Outline", with_points(["Membrane"], ["Genes"], ["ATP"]))

    done = result(client, request_summary(client, new_material(client), style))

    assert done["content"]["missing_points"] == []


def test_the_model_is_given_the_points_to_cover(client: TestClient, model: FakeModel) -> None:
    model.answer("Outline", with_points(["Membrane", "Division"], [], []))

    request_summary(client, new_material(client), "study_guide")

    [call] = [call for call in model.calls if call.schema == "StudyGuide"]
    assert "1.1 Membrane" in call.content
    assert "1.2 Division" in call.content
