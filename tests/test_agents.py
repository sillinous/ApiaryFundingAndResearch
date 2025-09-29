from textwrap import dedent

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models import catalog
from app.services.agent_orchestrator import AgentOrchestrator


def test_agent_discovers_new_markdown_link(configure_settings, tmp_path, monkeypatch):
    init_db()
    markdown_path = tmp_path / "test.md"
    markdown_path.write_text("Check https://example.com/bee-news for updates", encoding="utf-8")

    config_path = tmp_path / "scout.yaml"
    config_path.write_text(
        dedent(
            f"""
            jobs:
              - name: test-markdown
                type: markdown
                agent: test-agent
                schedule_minutes: 5
                params:
                  path: {markdown_path.as_posix()}
                  topic: trials
            """
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("APP_SCOUT_CONFIG_PATH", str(config_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    orchestrator = AgentOrchestrator()
    assert orchestrator.job_exists("test-markdown")
    orchestrator.enqueue_manual_run("test-markdown")

    with SessionLocal() as session:
        finding = (
            session.query(catalog.ScoutFinding)
            .filter_by(source_url="https://example.com/bee-news")
            .one_or_none()
        )
        assert finding is not None
        assert finding.status == "pending"
