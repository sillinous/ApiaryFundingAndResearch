from sqlalchemy import inspect

from app.db.session import db_engine
from app.models import catalog  # noqa: F401
from app.models.base import Base


def init_db() -> None:
    """Ensure auxiliary tables exist without disturbing generated tables."""

    inspector = inspect(db_engine)
    existing_tables = set(inspector.get_table_names())
    if {"question_annotations", "scout_runs", "scout_findings"}.issubset(existing_tables):
        return

    Base.metadata.create_all(bind=db_engine)
