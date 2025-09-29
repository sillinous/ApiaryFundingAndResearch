from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ScoutJob:
    name: str
    type: str
    agent: str
    schedule_minutes: int
    params: dict[str, Any]


@dataclass(slots=True)
class CandidateFinding:
    title: str
    summary: str
    source_url: str
    metadata: dict[str, Any] | None = None


@dataclass(slots=True)
class ScoutResult:
    job_name: str
    findings: list[CandidateFinding]
    details: dict[str, Any]

    @property
    def new_count(self) -> int:
        return len(self.findings)
