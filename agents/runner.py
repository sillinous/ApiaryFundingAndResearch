from __future__ import annotations

from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from agents.markdown import scan_markdown
from agents.types import CandidateFinding, ScoutJob, ScoutResult
from app.db.session import SessionLocal
from app.models import catalog


def _existing_urls(session) -> set[str]:
    source_urls = session.execute(select(catalog.Source.url)).scalars().all()
    finding_urls = session.execute(select(catalog.ScoutFinding.source_url)).scalars().all()
    return set(source_urls) | set(finding_urls)


def _handle_markdown(job: ScoutJob, existing: set[str]) -> list[CandidateFinding]:
    path = Path(job.params.get("path", "perplexity.md"))
    topic = job.params.get("topic")
    candidates = scan_markdown(path, topic=topic)
    unique = [cand for cand in candidates if cand.source_url not in existing]
    return unique


def run_job(job: ScoutJob) -> ScoutResult:
    with SessionLocal() as session:
        run = catalog.ScoutRun(
            agent_name=job.agent,
            job_name=job.name,
            status="running",
            started_at=datetime.utcnow(),
            details=None,
        )
        session.add(run)
        session.commit()
        session.refresh(run)

        findings: list[CandidateFinding] = []
        try:
            existing = _existing_urls(session)
            if job.type == "markdown":
                findings = _handle_markdown(job, existing)
            else:
                raise ValueError(f"Unsupported job type: {job.type}")

            for candidate in findings:
                record = catalog.ScoutFinding(
                    run_id=run.id,
                    title=candidate.title,
                    summary=candidate.summary,
                    source_url=candidate.source_url,
                    metadata_json=candidate.metadata,
                    status="pending",
                )
                session.add(record)

            run.status = "completed"
            run.finished_at = datetime.utcnow()
            run.details = {
                "discovered": len(findings),
                "job_type": job.type,
            }
            session.commit()
        except Exception as exc:  # pragma: no cover - defensive
            session.rollback()
            run.status = "failed"
            run.finished_at = datetime.utcnow()
            run.details = {"error": str(exc)}
            session.add(run)
            session.commit()
            raise

    return ScoutResult(job_name=job.name, findings=findings, details=run.details or {})
