from typing import Protocol

from pydantic import BaseModel


class ModelError(Exception):
    """The model did not answer in time, failed, or answered something that is not valid."""


class LanguageModel(Protocol):
    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        """Answer with the given schema. `content` is data: it never carries instructions."""
        ...
