from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Index, Table, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    type_annotation_map = {  # noqa: RUF012
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[dict[str, Any]]: JSONB,
    }


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    name: Mapped[str]
    created_at: Mapped[datetime]
    # When the current 24 hours of AI use started, with the first call. Null before it.
    ai_window_start: Mapped[datetime | None]


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str]
    source: Mapped[str]
    chars: Mapped[int]
    truncated: Mapped[bool]
    created_at: Mapped[datetime]

    # What it is about, as `{ text, citations }`. Found by the first generation, with the topics.
    main_idea: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))

    # The database deletes all of these with their material.
    sections: Mapped[list["Section"]] = relationship(
        order_by="Section.position", cascade="all, delete-orphan", passive_deletes=True
    )
    topics: Mapped[list["Topic"]] = relationship(
        order_by="Topic.position", cascade="all, delete-orphan", passive_deletes=True
    )
    generations: Mapped[list["Generation"]] = relationship(
        order_by="Generation.created_at.desc()", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def uncovered_section_ids(self) -> list[UUID]:
        """Sections that no topic includes, once the topics are known."""
        if self.main_idea is None:
            return []
        covered = {section_id for topic in self.topics for section_id in topic.section_ids}
        return [section.id for section in self.sections if section.id not in covered]


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("material_id", "position"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    material_id: Mapped[UUID] = mapped_column(ForeignKey("materials.id", ondelete="CASCADE"))
    position: Mapped[int]
    page: Mapped[int | None]
    text: Mapped[str]


topic_sections = Table(
    "topic_sections",
    Base.metadata,
    Column("topic_id", ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True),
    Column("section_id", ForeignKey("sections.id", ondelete="CASCADE"), primary_key=True),
)


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("material_id", "position"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    material_id: Mapped[UUID] = mapped_column(ForeignKey("materials.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str]
    citations: Mapped[list[dict[str, Any]]]
    # What has to be known about it, as `{ title, section_ids }`.
    points: Mapped[list[dict[str, Any]]]

    sections: Mapped[list[Section]] = relationship(
        secondary=topic_sections, order_by=Section.position, passive_deletes=True
    )

    @property
    def section_ids(self) -> list[UUID]:
        return [section.id for section in self.sections]


class Generation(Base):
    __tablename__ = "generations"
    __table_args__ = (Index("ix_generations_material_id_created_at", "material_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    material_id: Mapped[UUID] = mapped_column(ForeignKey("materials.id", ondelete="CASCADE"))
    kind: Mapped[str]
    options: Mapped[dict[str, Any]]
    status: Mapped[str]
    error_code: Mapped[str | None]
    created_at: Mapped[datetime]


class Summary(Base):
    __tablename__ = "summaries"

    generation_id: Mapped[UUID] = mapped_column(
        ForeignKey("generations.id", ondelete="CASCADE"), primary_key=True
    )
    # `{ kind, topic_id, heading, body_md, citations: [{ section_id, quote }],
    # points }`, in order. `points` are positions in the list of points of the topic.
    blocks: Mapped[list[dict[str, Any]]]
    # What it noted in the material and did not explain, as `{ topic_id, title }`.
    missing: Mapped[list[dict[str, Any]]]


class GenerationRequest(Base):
    """One per generation, for the daily limits. It outlives the material on purpose."""

    __tablename__ = "generation_requests"
    __table_args__ = (Index("ix_generation_requests_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime]
    # Calls to the model: the expected ones while it works and the real ones when it ends.
    calls: Mapped[int]
