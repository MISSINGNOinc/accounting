"""Async database session and engine. All DB access goes through this layer.
Session is scoped per request by X-Project-Id header (one engine per project DB).
"""
import threading
from typing import Any

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.config import settings
from backend.projects import get_database_url, get_default_project_id


# One engine and session factory per project (database URL); created lazily.
_engines: dict[str, Any] = {}
_session_factories: dict[str, async_sessionmaker[AsyncSession]] = {}
_lock = threading.Lock()


def _get_engine(project_id: str):
    """Return async engine for the project; creates and caches per database_url."""
    url = get_database_url(project_id)
    if not url:
        return None
    with _lock:
        if project_id not in _engines:
            _engines[project_id] = create_async_engine(
                url,
                echo=settings.debug,
                future=True,
            )
    return _engines[project_id]


def _get_session_factory(project_id: str) -> async_sessionmaker[AsyncSession] | None:
    """Return async session factory for the project; creates and caches."""
    engine = _get_engine(project_id)
    if engine is None:
        return None
    with _lock:
        if project_id not in _session_factories:
            _session_factories[project_id] = async_sessionmaker(
                engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )
    return _session_factories[project_id]


class Base(DeclarativeBase):
    """Base for all ORM models."""

    pass


async def get_db(request: Request):
    """Dependency that yields an async session for the project in X-Project-Id header."""
    project_id = request.headers.get("X-Project-Id") or get_default_project_id()
    if not project_id:
        raise HTTPException(
            status_code=400,
            detail="Missing project context: set X-Project-Id header or configure a default project.",
        )
    url = get_database_url(project_id)
    if not url:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
    session_factory = _get_session_factory(project_id)
    if session_factory is None:
        raise HTTPException(status_code=503, detail="Database not available for project")
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
