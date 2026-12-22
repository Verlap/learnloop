"""Stands in for Gemini with stored responses about TEXT."""

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from app.llm import ModelError

CELL = "The cell is the basic unit of life. " + "Every living thing has cells. " * 60
NUCLEUS = "The nucleus stores the genetic material. " + "It directs the cell. " * 80
ENERGY = "Mitochondria release the energy of food. " + "Muscles have many of them. " * 70
# Long enough for each paragraph to be a section: 1 is the cell, 2 the nucleus and 3 the energy.
TEXT = f"{CELL}\n\n{NUCLEUS}\n\n{ENERGY}"

CITE_CELL = {"section": 1, "quote": "The cell is the basic unit of life."}
CITE_NUCLEUS = {"section": 2, "quote": "The nucleus stores the genetic material."}
CITE_ENERGY = {"section": 3, "quote": "Mitochondria release the energy of food."}
INVENTED = {"section": 1, "quote": "The cell was discovered on Mars in 1950."}


def item(topic: int, *citations: dict[str, Any], **fields: str) -> dict[str, Any]:
    return {"topic": topic, "citations": list(citations), **(fields or {"text": f"About {topic}"})}


OUTLINE: dict[str, Any] = {
    "main_idea": {"text": "Cells are the basis of life.", "citations": [CITE_CELL]},
    "topics": [
        {"title": "The cell", "sections": [1], "citations": [CITE_CELL]},
        {"title": "The nucleus", "sections": [2], "citations": [CITE_NUCLEUS]},
        {"title": "Energy", "sections": [3], "citations": [CITE_ENERGY]},
    ],
}
ITEMS = [item(1, CITE_CELL), item(2, CITE_NUCLEUS), item(3, CITE_ENERGY)]

RESPONSES: dict[str, dict[str, Any]] = {
    "Outline": OUTLINE,
    "BriefSummary": {"ideas": ITEMS},
    "DetailedSummary": {"topics": ITEMS},
    "SimpleSummary": {"topics": ITEMS, "example": item(3, CITE_ENERGY, text="Like muscles.")},
    "StudyGuide": {
        "concepts": [
            item(1, CITE_CELL, term="Cell", definition="Unit of life"),
            item(2, CITE_NUCLEUS, term="Nucleus", definition="Stores genes"),
        ],
        "questions": [item(3, CITE_ENERGY, question="What do they release?", answer="Energy")],
    },
}


@dataclass(frozen=True)
class Call:
    instructions: str
    content: str
    schema: str


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[Call] = []
        self._next: dict[str, list[dict[str, Any] | Exception]] = {}

    def answer(self, schema: str, *responses: dict[str, Any] | Exception) -> None:
        """Give these responses, in order, before going back to the usual one."""
        self._next.setdefault(schema, []).extend(responses)

    def called(self, schema: str) -> int:
        return sum(call.schema == schema for call in self.calls)

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        self.calls.append(Call(instructions, content, schema.__name__))
        queue = self._next.get(schema.__name__)
        response = queue.pop(0) if queue else deepcopy(RESPONSES[schema.__name__])
        if isinstance(response, Exception):
            raise response
        try:
            return schema.model_validate(response)
        except ValidationError as exc:
            raise ModelError("Invalid response") from exc
