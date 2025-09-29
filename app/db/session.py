from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
if settings.sql_database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

db_engine = create_engine(settings.sql_database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, future=True)


def get_db():
    """FastAPI dependency that yields a SQLAlchemy session."""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
