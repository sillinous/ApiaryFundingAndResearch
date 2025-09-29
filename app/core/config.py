from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = Field(default="Apiary Funding & Research")
    app_env: str = Field(default="development")
    database_url: str = Field(
        default=f"sqlite:///{(Path(__file__).resolve().parents[2] / 'data' / 'bee_research_insights.sqlite').as_posix()}"
    )
    additional_database_url: str | None = Field(
        default=None,
        description="Optional override for write-heavy operations (defaults to database_url)",
    )
    allowed_origins: list[str] = Field(default_factory=lambda: ["*"])
    log_level: str = Field(default="INFO")
    scheduler_enabled: bool = Field(default=True)
    scheduler_interval_minutes: int = Field(default=60)
    scout_config_path: Path = Field(
        default=Path("config/scout_feeds.yaml"),
        description="YAML file that enumerates scouting feeds",
    )

    model_config = SettingsConfigDict(env_file=".env", env_prefix="APP_", env_file_encoding="utf-8")

    @property
    def sql_database_url(self) -> str:
        return self.additional_database_url or self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
