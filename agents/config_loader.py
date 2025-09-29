from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from agents.types import ScoutJob


def load_jobs(config_path: Path) -> list[ScoutJob]:
    if not config_path.exists():
        return []

    data: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    jobs_data = data.get("jobs", [])
    jobs: list[ScoutJob] = []
    for item in jobs_data:
        jobs.append(
            ScoutJob(
                name=item["name"],
                type=item.get("type", "markdown"),
                agent=item.get("agent", "scout"),
                schedule_minutes=int(item.get("schedule_minutes", 120)),
                params={k: v for k, v in item.get("params", {}).items()},
            )
        )
    return jobs
