from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.content import BlockKind, Style


class SummaryOptions(BaseModel):
    style: Style


class GenerationInput(BaseModel):
    kind: Literal["summary"]
    options: SummaryOptions
    # Make a new one even if there is one with the same options, which is kept.
    regenerate: bool = False


class SourceCitation(BaseModel):
    section_id: UUID
    quote: str


class TextWithCitations(BaseModel):
    text: str
    citations: list[SourceCitation]


class SummaryBlock(BaseModel):
    kind: BlockKind
    topic_id: UUID
    heading: str | None
    body_md: str
    citations: list[SourceCitation]


class MissingPoints(BaseModel):
    topic: str
    points: list[str]


class SummaryContent(BaseModel):
    blocks: list[SummaryBlock]
    # Titles of the topics of the material that no block deals with.
    missing_topics: list[str]
    # Key points left out of the topics that it does deal with. Only for the complete styles.
    missing_points: list[MissingPoints]


class GenerationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    material_id: UUID
    kind: Literal["summary"]
    options: SummaryOptions
    status: Literal["pending", "ready", "failed"]
    error_code: str | None
    created_at: datetime


class GenerationDetailResponse(GenerationResponse):
    content: SummaryContent | None
