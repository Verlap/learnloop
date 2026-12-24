from collections.abc import Callable
from typing import Protocol

from pydantic import BaseModel

# The longest that a call to the model can take.
MAX_CALL_SECONDS = 60


class ModelError(Exception):
    """The model did not answer in time, failed, or answered something that is not valid.

    `temporary` means that the service was busy or out of reach, so waiting can help.
    """

    def __init__(self, message: str, *, temporary: bool = False) -> None:
        super().__init__(message)
        self.temporary = temporary


class LanguageModel(Protocol):
    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        """Answer with the given schema. `content` is data: it never carries instructions."""
        ...


class DeadlineModel:
    """Refuses to start a call that could end after the time given to the whole work."""

    def __init__(self, model: LanguageModel, seconds: float, clock: Callable[[], float]) -> None:
        self._model = model
        self._clock = clock
        self._last_start = clock() + seconds - MAX_CALL_SECONDS

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        if self._clock() > self._last_start:
            raise ModelError("There is no time left for another call")
        return self._model.generate(instructions=instructions, content=content, schema=schema)


class CountingModel:
    """Counts the calls, including the ones that fail: they use quota too."""

    def __init__(self, model: LanguageModel) -> None:
        self._model = model
        self.calls = 0

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        self.calls += 1
        return self._model.generate(instructions=instructions, content=content, schema=schema)
