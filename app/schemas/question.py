from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Source(BaseModel):
    id: int
    label: str
    url: str

    class Config:
        from_attributes = True


class ChallengeSection(BaseModel):
    id: int
    display_order: int
    section_title: str
    section_summary: str
    sources: list[Source] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ChallengeSummary(BaseModel):
    id: int
    display_order: int
    challenge: str
    details: str
    sources: list[Source] = Field(default_factory=list)

    class Config:
        from_attributes = True


class LimitingFactor(BaseModel):
    id: int
    display_order: int
    factor: str
    description: str
    category: str
    sources: list[Source] = Field(default_factory=list)

    class Config:
        from_attributes = True


class QuestionAnnotation(BaseModel):
    reviewer: str | None = None
    review_status: str = "pending"
    tags: list[str] | None = None
    notes: str | None = None
    updated_at: datetime

    class Config:
        from_attributes = True


class Question(BaseModel):
    id: int
    slug: str
    question: str
    summary: str
    sources: list[Source] = Field(default_factory=list)
    sections: list[ChallengeSection] = Field(default_factory=list)
    summary_rows: list[ChallengeSummary] = Field(default_factory=list)
    limiting_factors: list[LimitingFactor] = Field(default_factory=list)
    annotation: QuestionAnnotation | None = None

    class Config:
        from_attributes = True


class QuestionListItem(BaseModel):
    id: int
    slug: str
    question: str
    summary: str
    review_status: str | None = None
    tags: list[str] | None = None


class QuestionAnnotationUpdate(BaseModel):
    reviewer: str | None = Field(default=None)
    review_status: str | None = Field(default=None)
    tags: list[str] | None = Field(default=None)
    notes: str | None = Field(default=None)


class ScoutFinding(BaseModel):
    id: int
    run_id: int
    title: str
    summary: str
    source_url: str
    metadata: dict[str, Any] | None = Field(default=None, alias="metadata_json")
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        populate_by_name = True


class ScoutFindingStatusUpdate(BaseModel):
    status: str
    notes: str | None = None


class ScoutRun(BaseModel):
    id: int
    agent_name: str
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    details: str | None = None
    findings: list[ScoutFinding] = Field(default_factory=list)

    class Config:
        from_attributes = True
