from collections.abc import Callable
from typing import Protocol

from pydantic import BaseModel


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
    def __init__(self, model: LanguageModel, seconds: float, clock: Callable[[], float]) -> None:
        self._model = model

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        return self._model.generate(instructions=instructions, content=content, schema=schema)
