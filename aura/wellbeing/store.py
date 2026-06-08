"""Database session management and high-level persistence helpers."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator, Optional

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from aura.config import get_settings
from aura.emotion.text_model import EmotionResult
from aura.wellbeing.models import Base, Nudge, Signal

_engine = None
_SessionLocal: Optional[sessionmaker] = None


def init_db(db_url: str | None = None):
    """Create the engine/tables. Safe to call repeatedly."""
    global _engine, _SessionLocal
    url = db_url or get_settings().db_url
    _engine = create_engine(url, connect_args={"check_same_thread": False}
                            if url.startswith("sqlite") else {})
    Base.metadata.create_all(_engine)
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session context manager."""
    if _SessionLocal is None:
        init_db()
    assert _SessionLocal is not None
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def record_signal(
    *,
    source: str,
    result: EmotionResult,
    channel: str = "",
    text: str = "",
    after_hours: bool = False,
    meeting_load: int = 0,
    created_at: datetime | None = None,
) -> dict:
    """Persist an emotion result as a Signal, honoring the privacy setting for raw text."""
    settings = get_settings()
    excerpt = (text[:280] if settings.store_raw_text else "")
    with session_scope() as s:
        sig = Signal(
            source=source,
            channel=channel,
            label=result.label,
            sentiment=result.sentiment,
            score=result.score,
            after_hours=after_hours,
            meeting_load=meeting_load,
            excerpt=excerpt,
        )
        if created_at is not None:
            sig.created_at = created_at
        s.add(sig)
        s.flush()
        return sig.as_dict()


def add_nudge(*, kind: str, title: str, body: str, burnout: float, source: str) -> dict:
    with session_scope() as s:
        n = Nudge(kind=kind, title=title, body=body,
                  burnout_at_time=burnout, source=source)
        s.add(n)
        s.flush()
        return n.as_dict()


def recent_signals(days: int = 7) -> list[Signal]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with session_scope() as s:
        rows = s.scalars(
            select(Signal).where(Signal.created_at >= since).order_by(Signal.created_at)
        ).all()
        # detach copies for use outside the session
        return [Signal(**{k: v for k, v in r.as_dict().items()
                          if k in {"source", "channel", "label", "sentiment", "score",
                                   "after_hours", "meeting_load"}},
                       created_at=datetime.fromisoformat(r.as_dict()["created_at"]))
                for r in rows]


def recent_nudges(limit: int = 20) -> list[dict]:
    with session_scope() as s:
        rows = s.scalars(
            select(Nudge).order_by(Nudge.created_at.desc()).limit(limit)
        ).all()
        return [r.as_dict() for r in rows]


def reset() -> None:
    """Drop and recreate all tables (used by the demo seeder and tests)."""
    if _engine is None:
        init_db()
    assert _engine is not None
    Base.metadata.drop_all(_engine)
    Base.metadata.create_all(_engine)
