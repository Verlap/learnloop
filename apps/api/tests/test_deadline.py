import pytest
from pydantic import BaseModel

from app.llm import DeadlineModel, ModelError


class Answer(BaseModel):
    text: str = "ok"


class SlowModel:
    def __init__(self) -> None:
        self.now = 0.0
        self.calls = 0

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        self.calls += 1
        self.now += 60
        return schema()


def test_no_call_starts_when_it_could_end_after_the_deadline() -> None:
    slow = SlowModel()
    model = DeadlineModel(slow, seconds=280, clock=lambda: slow.now)

    for _ in range(4):
        model.generate(instructions="", content="", schema=Answer)

    with pytest.raises(ModelError, match="time") as excinfo:
        model.generate(instructions="", content="", schema=Answer)
    assert slow.calls == 4
    assert not excinfo.value.temporary
