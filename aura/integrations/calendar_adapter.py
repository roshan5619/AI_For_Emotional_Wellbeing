"""Calendar adapter — meeting-load awareness.

Turns a day's events into a load signal: meeting count, back-to-back stretches, and any
events scheduled after hours all feed the burnout model. Connector-agnostic; a real
Google/Outlook calendar adapter only changes how events are fetched.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from aura.emotion.text_model import EmotionResult
from aura.integrations.base import Adapter, IngestResult, is_after_hours
from aura.wellbeing import store


class CalendarAdapter(Adapter):
    source = "calendar"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        """Ingest a day's events. ``payload = {"date": iso, "events": [{start, end, title}]}``."""
        events = payload.get("events", [])
        day = _parse_ts(payload.get("date"))
        count = len(events)
        back_to_back = _count_back_to_back(events)
        after = any(is_after_hours(_parse_ts(e.get("start"))) for e in events)

        # A heavy calendar reads as mild negative sentiment (pressure), surfaced as fear.
        pressure = min(count / 6.0, 1.0)
        sentiment = -0.5 * pressure - (0.2 if back_to_back >= 3 else 0.0)
        label = "fear" if sentiment < -0.3 else "neutral"
        result = EmotionResult(label=label, score=pressure,
                               distribution={label: 1.0}, sentiment=sentiment,
                               source="calendar")
        row = store.record_signal(
            source=self.source, result=result,
            channel="calendar", text="", after_hours=after,
            meeting_load=count, created_at=day,
        )
        res = IngestResult(
            source=self.source, label=label, sentiment=sentiment,
            channel="calendar", after_hours=after, meeting_load=count, signal=row,
        )
        res.extra = {"meeting_count": count, "back_to_back": back_to_back,
                     "after_hours_events": after}
        return res


def _count_back_to_back(events: list[dict]) -> int:
    times = sorted((e for e in events if e.get("start") and e.get("end")),
                   key=lambda e: e["start"])
    streak = 0
    for prev, cur in zip(times, times[1:]):
        if prev["end"] == cur["start"]:
            streak += 1
    return streak


def _parse_ts(ts: str | None) -> datetime:
    if not ts:
        return datetime.now()
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return datetime.now()
