from __future__ import annotations

from logging import getLogger

from agents.config_loader import load_jobs
from agents.runner import run_job
from app.core.config import Settings, get_settings

logger = getLogger(__name__)


class AgentOrchestrator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._jobs = {job.name: job for job in load_jobs(self.settings.scout_config_path)}

    def reload(self) -> None:
        self._jobs = {job.name: job for job in load_jobs(self.settings.scout_config_path)}

    def job_exists(self, job_name: str) -> bool:
        return job_name in self._jobs

    def list_jobs(self) -> list[str]:
        return list(self._jobs.keys())

    def enqueue_manual_run(self, job_name: str) -> None:
        job = self._jobs.get(job_name)
        if not job:
            raise ValueError(f"Unknown job '{job_name}'")
        result = run_job(job)
        logger.info("Agent run completed", extra={"job": job_name, "findings": result.new_count})


__all__ = ["AgentOrchestrator"]
