import pytest

from app import content
from app.content import Material, make_outline
from app.llm import ModelError
from tests.fake_model import CELL, ENERGY, NUCLEUS, FakeModel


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
