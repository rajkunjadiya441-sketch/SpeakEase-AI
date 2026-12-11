"""Database engine and session management."""
from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import SQL_ECHO, get_database_url


def normalize_database_url(url: str) -> str:
    cleaned = (url or "").strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
    return cleaned


def _attach_sqlite_pragmas(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    raw_url = database_url if database_url is not None else get_database_url()
    if not raw_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set DATABASE_URL to your Supabase/PostgreSQL connection string."
        )
    url = normalize_database_url(raw_url)
    kwargs: dict[str, Any] = {"echo": SQL_ECHO, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_pre_ping"] = True
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        _attach_sqlite_pragmas(engine)
    return engine


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None
_cached_url: str | None = None


def get_engine() -> Engine:
    global _engine, _session_factory, _cached_url
    current_url = get_database_url()
    if _engine is None or _cached_url != current_url:
        _engine = create_db_engine(current_url)
        _session_factory = sessionmaker(
            bind=_engine, autoflush=False, autocommit=False, expire_on_commit=False
        )
        _cached_url = current_url
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    get_engine()
    assert _session_factory is not None
    return _session_factory


def reset_engine() -> None:
    global _engine, _session_factory, _cached_url
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
    _cached_url = None


def get_db() -> Generator[Session, None, None]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()
