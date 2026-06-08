"""Shared contract and helpers for integration adapters."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from aura.emotion.text_model import analyze_text
from aura.wellbeing import store


def is_after_hours(when: datetime) -> bool:
    """Healthy hours = Mon-Fri, 08:00-19:00 local. Outside that counts as after-hours."""
    if when.weekday() >= 5:  # Saturday/Sunday
        return True
    return when.hour < 8 or when.hour >= 19


@dataclass
class IngestResult:
    """What an adapter returns after analyzing an inbound item."""

    source: str
    label: str
    sentiment: float
    channel: str = ""
    after_hours: bool = False
    meeting_load: int = 0
    signal: dict = field(default_factory=dict)   # the persisted Signal row
    extra: dict = field(default_factory=dict)     # adapter-specific payload (e.g. rewrite)

    def as_dict(self) -> dict:
        return {
            "source": self.source,
            "label": self.label,
            "sentiment": round(self.sentiment, 4),
            "channel": self.channel,
            "after_hours": self.after_hours,
            "meeting_load": self.meeting_load,
            "signal": self.signal,
            **({"extra": self.extra} if self.extra else {}),
        }


class Adapter(ABC):
    """Base class for every surface Aura listens on."""

    #: short identifier stored on each Signal (e.g. "teams", "email")
    source: str = "generic"

    @abstractmethod
    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        """Parse a raw inbound payload, analyze it, persist a signal, and return the result."""
        raise NotImplementedError

    # Convenience used by most adapters -----------------------------------
    def _analyze_and_store(
        self,
        text: str,
        *,
        channel: str = "",
        when: datetime | None = None,
        meeting_load: int = 0,
    ) -> IngestResult:
        when = when or datetime.now()
        result = analyze_text(text)
        after = is_after_hours(when)
        row = store.record_signal(
            source=self.source,
            result=result,
            channel=channel,
            text=text,
            after_hours=after,
            meeting_load=meeting_load,
            created_at=when.astimezone().replace(tzinfo=None)
            if when.tzinfo else when,
        )
        return IngestResult(
            source=self.source,
            label=result.label,
            sentiment=result.sentiment,
            channel=channel,
            after_hours=after,
            meeting_load=meeting_load,
            signal=row,
        )
