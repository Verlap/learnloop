"""A part says which points and notes it explains, and the review checks that it is true."""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.accounts import register
from tests.fake_model import (
    CITE_CELL,
    CITE_NUCLEUS,
    INVENTED,
    ITEMS,
    OUTLINE,
    FakeModel,
    item,
)
from tests.generations import new_material, request_summary, result


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


@pytest.fixture(autouse=True)
def points(model: FakeModel) -> None:
    first = OUTLINE["topics"][0] | {
        "points": [{"title": "Membrane", "sections": [1]}, {"title": "Division", "sections": [1]}]
    }
    model.answer("Outline", OUTLINE | {"topics": [first, *OUTLINE["topics"][1:]]})


def detailed(client: TestClient, model: FakeModel) -> list[dict[str, Any]]:
    part = ITEMS[0] | {"points": ["1.1", "1.2"], "explains": [1]}
    notes = [{"topic": 1, "title": "Size", "sections": [1]}]
    model.answer("DetailedSummary", {"notes": notes, "topics": [part, *ITEMS[1:]]})
    done = result(client, request_summary(client, new_material(client), "detailed"))
    assert done["status"] == "ready"
    missing: list[dict[str, Any]] = done["content"]["missing_points"]
    return missing


def test_what_the_review_finds_explained_is_not_missing(
    client: TestClient, model: FakeModel
) -> None:
    assert detailed(client, model) == []


def test_points_and_notes_that_are_only_claimed_are_named(
    client: TestClient, model: FakeModel
) -> None:
    model.unexplained = ["Division", "Size"]

    assert detailed(client, model) == [{"topic": "The cell", "points": ["Division", "Size"]}]
    # It does not take more calls, and what is written stays.
    assert len(model.calls) == 4


def test_a_claim_without_a_verdict_does_not_count(
    client: TestClient, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tests.fake_model.review_claims", lambda *_: [])

    assert detailed(client, model) == [
        {"topic": "The cell", "points": ["Membrane", "Division", "Size"]}
    ]


def test_the_review_gets_each_claim_with_the_statements_of_its_part(
    client: TestClient, model: FakeModel
) -> None:
    part = item(1, CITE_CELL, text="One. Two.") | {"points": ["1.2"]}
    model.answer("DetailedSummary", {"topics": [ITEMS[1], part, ITEMS[2]]})

    request_summary(client, new_material(client), "detailed")

    last = model.calls[-1]
    assert '<claim number="1" statements="2-3">Division</claim>' in last.content
    assert "Division" not in last.instructions


@pytest.mark.parametrize(
    ("citation", "reason"),
    [
        (INVENTED, "it is not in the material"),
        (CITE_NUCLEUS | {"section": 1}, "it is in another section"),
        (CITE_CELL | {"quote": "The"}, "it is too short"),
        (CITE_CELL | {"section": 99}, "the section does not exist"),
    ],
)
def test_the_log_says_why_a_quote_is_discarded_without_repeating_it(
    client: TestClient,
    model: FakeModel,
    caplog: pytest.LogCaptureFixture,
    citation: dict[str, Any],
    reason: str,
) -> None:
    model.answer("BriefSummary", {"ideas": [*ITEMS, *ITEMS[:1], item(1, citation)]})

    with caplog.at_level(logging.WARNING, logger="app.content"):
        request_summary(client, new_material(client))

    assert reason in caplog.text
    assert "Mars" not in caplog.text
    assert "genetic" not in caplog.text
