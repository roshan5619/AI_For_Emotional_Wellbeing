"""SQLAlchemy ORM models for Aura's local store."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Signal(Base):
    """A single emotional data point captured from any integration surface."""

    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)

    source: Mapped[str] = mapped_column(String(40), index=True)   # teams, email, codereview...
    channel: Mapped[str] = mapped_column(String(120), default="")  # e.g. "#payments-team"
    label: Mapped[str] = mapped_column(String(20))                # dominant emotion
    sentiment: Mapped[float] = mapped_column(Float)               # valence [-1, 1]
    score: Mapped[float] = mapped_column(Float, default=0.0)      # top-label confidence

    # Contextual flags that feed the burnout model.
    after_hours: Mapped[bool] = mapped_column(default=False)
    meeting_load: Mapped[int] = mapped_column(Integer, default=0)  # meetings that day, if known

    # Raw text is only stored when privacy settings allow it.
    excerpt: Mapped[str] = mapped_column(Text, default="")

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat(),
            "source": self.source,
            "channel": self.channel,
            "label": self.label,
            "sentiment": round(self.sentiment, 4),
            "score": round(self.score, 4),
            "after_hours": self.after_hours,
            "meeting_load": self.meeting_load,
            "excerpt": self.excerpt,
        }


class Nudge(Base):
    """A well-being intervention delivered to the user."""

    __tablename__ = "nudges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    kind: Mapped[str] = mapped_column(String(40))      # break, reframe, gratitude, escalate...
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    burnout_at_time: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(20), default="rule")  # "claude" or "rule"

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat(),
            "kind": self.kind,
            "title": self.title,
            "body": self.body,
            "burnout_at_time": round(self.burnout_at_time, 1),
            "source": self.source,
        }
