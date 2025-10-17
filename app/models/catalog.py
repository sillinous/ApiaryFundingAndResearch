from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

question_sources = Table(
    "question_sources",
    Base.metadata,
    Column("question_id", ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True),
    Column("source_id", ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True),
)

section_sources = Table(
    "section_sources",
    Base.metadata,
    Column("section_id", ForeignKey("challenge_sections.id", ondelete="CASCADE"), primary_key=True),
    Column("source_id", ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True),
)

summary_sources = Table(
    "summary_sources",
    Base.metadata,
    Column("summary_id", ForeignKey("challenge_summary.id", ondelete="CASCADE"), primary_key=True),
    Column("source_id", ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True),
)

limiting_factor_sources = Table(
    "limiting_factor_sources",
    Base.metadata,
    Column("factor_id", ForeignKey("limiting_factors.id", ondelete="CASCADE"), primary_key=True),
    Column("source_id", ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True),
)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str] = mapped_column(String, nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=False, unique=True)

    questions: Mapped[list["Question"]] = relationship(
        back_populates="sources", secondary=question_sources, lazy="selectin"
    )


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    sections: Mapped[list[ChallengeSection]] = relationship(
        back_populates="question", lazy="selectin", order_by="ChallengeSection.display_order"
    )
    summary_rows: Mapped[list[ChallengeSummary]] = relationship(
        back_populates="question", lazy="selectin", order_by="ChallengeSummary.display_order"
    )
    limiting_factors: Mapped[list[LimitingFactor]] = relationship(
        back_populates="question", lazy="selectin", order_by="LimitingFactor.display_order"
    )
    sources: Mapped[list[Source]] = relationship(
        back_populates="questions", secondary=question_sources, lazy="selectin"
    )
    annotation: Mapped[QuestionAnnotation | None] = relationship(
        back_populates="question", uselist=False, lazy="selectin"
    )


class ChallengeSection(Base):
    __tablename__ = "challenge_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    section_title: Mapped[str] = mapped_column(Text, nullable=False)
    section_summary: Mapped[str] = mapped_column(Text, nullable=False)

    question: Mapped[Question] = relationship(back_populates="sections")
    sources: Mapped[list[Source]] = relationship(
        back_populates="sections", secondary=section_sources, lazy="selectin"
    )


Source.sections = relationship(  # type: ignore[attr-defined]
    "ChallengeSection", secondary=section_sources, back_populates="sources", lazy="selectin"
)


class ChallengeSummary(Base):
    __tablename__ = "challenge_summary"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    challenge: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)

    question: Mapped[Question] = relationship(back_populates="summary_rows")
    sources: Mapped[list[Source]] = relationship(
        back_populates="summary_rows", secondary=summary_sources, lazy="selectin"
    )


Source.summary_rows = relationship(  # type: ignore[attr-defined]
    "ChallengeSummary", secondary=summary_sources, back_populates="sources", lazy="selectin"
)


class LimitingFactor(Base):
    __tablename__ = "limiting_factors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    factor: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)

    question: Mapped[Question] = relationship(back_populates="limiting_factors")
    sources: Mapped[list[Source]] = relationship(
        back_populates="limiting_factors", secondary=limiting_factor_sources, lazy="selectin"
    )


Source.limiting_factors = relationship(  # type: ignore[attr-defined]
    "LimitingFactor", secondary=limiting_factor_sources, back_populates="sources", lazy="selectin"
)


class QuestionAnnotation(Base):
    __tablename__ = "question_annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), unique=True
    )
    reviewer: Mapped[str | None] = mapped_column(String, nullable=True)
    review_status: Mapped[str] = mapped_column(String, default="pending", nullable=False)
    tags: Mapped[list[str] | None] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    question: Mapped[Question] = relationship(back_populates="annotation")


class ScoutRun(Base):
    __tablename__ = "scout_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agent_name: Mapped[str] = mapped_column(String, nullable=False)
    job_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, default="pending", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    findings: Mapped[list["ScoutFinding"]] = relationship(back_populates="run", lazy="selectin")


class ScoutFinding(Base):
    __tablename__ = "scout_findings"
    __table_args__ = (UniqueConstraint("source_url", name="uq_scout_source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("scout_runs.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(String, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    status: Mapped[str] = mapped_column(String, default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    run: Mapped[ScoutRun] = relationship(back_populates="findings")
