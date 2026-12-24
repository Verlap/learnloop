import re
from typing import Any

import pytest

from app import content
from app.content import Material, Topic, make_outline, make_summary
from app.llm import ModelError
from tests.fake_model import CELL, ENERGY, NUCLEUS, FakeModel, item


@pytest.mark.parametrize(("temporary", "waits"), [(True, [10]), (False, [])])
def test_only_a_temporary_failure_waits_before_the_retry(
    monkeypatch: pytest.MonkeyPatch, temporary: bool, waits: list[int]
) -> None:
    slept: list[float] = []
    monkeypatch.setattr(content, "sleep", slept.append, raising=False)
    model = FakeModel()
    model.answer("Outline", ModelError("Failed", temporary=temporary))

    make_outline(model, Material([CELL, NUCLEUS, ENERGY]))

    assert slept == waits
    assert model.called("Outline") == 2


def test_a_busy_service_gets_a_third_try(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr(content, "sleep", slept.append)
    model = FakeModel()
    model.answer("Outline", *[ModelError("Busy", temporary=True)] * 2)

    make_outline(model, Material([CELL, NUCLEUS, ENERGY]))

    assert slept == [10, 10]


def test_a_busy_service_does_not_use_up_the_retry_of_a_bad_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(content, "sleep", lambda _: None)
    model = FakeModel()
    model.answer("Outline", ModelError("Busy", temporary=True), ModelError("Bad"))

    make_outline(model, Material([CELL, NUCLEUS, ENERGY]))

    assert model.called("Outline") == 3


# Three topics that fill a part each.
LONG = Material(
    [f"Subject {number} is explained here. " + "Filler. " * 1250 for number in (1, 2, 3)]
)
TOPICS = [Topic(f"Subject {number}", [number], []) for number in (1, 2, 3)]
BUSY = [ModelError("Busy", temporary=True)] * 3


def detailed(asked: str) -> dict[str, Any]:
    [number] = [int(found) for found in re.findall(r"^(\d+)\. Subject", asked, re.MULTILINE)]
    cite = {"section": number, "quote": f"Subject {number} is explained here."}
    return {"topics": [item(number, cite)]}


@pytest.fixture
def by_parts(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    monkeypatch.setattr(content, "sleep", lambda _: None)
    model = FakeModel()
    model.respond["DetailedSummary"] = detailed
    return model


def test_a_part_lost_to_a_busy_service_is_made_at_the_end_and_goes_in_its_place(
    by_parts: FakeModel,
) -> None:
    by_parts.answer("DetailedSummary", *BUSY)

    blocks = make_summary(by_parts, LONG, TOPICS, "detailed").blocks

    assert [block.topic for block in blocks] == [1, 2, 3]
    assert by_parts.called("DetailedSummary") == 3 + 2 + 1


def test_a_part_that_is_still_busy_at_the_end_is_lost(by_parts: FakeModel) -> None:
    ok = [detailed(f"{number}. Subject") for number in (2, 3)]
    by_parts.answer("DetailedSummary", *BUSY, *ok, *BUSY)

    with pytest.raises(ModelError, match="Busy"):
        make_summary(by_parts, LONG, TOPICS, "detailed")


def test_two_busy_parts_in_a_row_stop_the_work_to_save_quota(by_parts: FakeModel) -> None:
    by_parts.answer("DetailedSummary", *BUSY, *BUSY)

    with pytest.raises(ModelError, match="Busy"):
        make_summary(by_parts, LONG, TOPICS, "detailed")

    assert by_parts.called("DetailedSummary") == 6
