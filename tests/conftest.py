import os
import shutil
from pathlib import Path

import pytest


def _sqlite_url(db_path: Path) -> str:
    return f"sqlite:///{db_path.as_posix()}"


@pytest.fixture(scope="session")
def temp_db_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    src = Path("data/bee_research_insights.sqlite")
    if not src.exists():
        raise RuntimeError("Seed database not found; run scripts/build_database.py first")
    tmp_dir = tmp_path_factory.mktemp("db")
    target = tmp_dir / "bee_research_insights.sqlite"
    shutil.copy(src, target)
    return target


@pytest.fixture(autouse=True)
def configure_settings(monkeypatch: pytest.MonkeyPatch, temp_db_path: Path):
    monkeypatch.setenv("APP_DATABASE_URL", _sqlite_url(temp_db_path))
    monkeypatch.setenv("APP_ENV", "test")
    from app.core.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
