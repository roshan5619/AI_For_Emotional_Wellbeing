"""Microsoft Teams adapter.

Accepts a Bot Framework-style ``Activity`` payload (the shape a Teams bot/outgoing webhook
posts), analyzes the message tone, persists a signal, and renders an Adaptive Card nudge that
a real bot would post back to the conversation. The simulated connector means you can exercise
the full flow locally; swapping in real Bot Framework auth is the only change needed for
production.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from aura.integrations.base import Adapter, IngestResult
from aura.interventions.engine import soften_message


def build_adaptive_card(title: str, body: str, *, accent: str = "good") -> dict:
    """Return a minimal Adaptive Card payload for a Teams nudge."""
    return {
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.4",
        "body": [
            {"type": "TextBlock", "text": "💜 Aura", "weight": "Bolder",
             "color": accent, "size": "Small"},
            {"type": "TextBlock", "text": title, "weight": "Bolder", "wrap": True},
            {"type": "TextBlock", "text": body, "wrap": True, "spacing": "Small"},
        ],
        "actions": [
            {"type": "Action.Submit", "title": "Thanks 🙏", "data": {"aura": "ack"}},
            {"type": "Action.Submit", "title": "Open dashboard",
             "data": {"aura": "open"}},
        ],
    }


class TeamsAdapter(Adapter):
    source = "teams"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        text = payload.get("text") or payload.get("message") or ""
        channel = (
            payload.get("channelData", {}).get("teamsChannelId")
            or payload.get("conversation", {}).get("name")
            or payload.get("channel", "")
        )
        when = _parse_ts(payload.get("timestamp"))
        result = self._analyze_and_store(text, channel=channel, when=when)

        # If the message reads tense, offer a softer rewrite the user can send instead.
        if result.sentiment < -0.3:
            result.extra["suggested_rewrite"] = soften_message(text, result.label)
            result.extra["card"] = build_adaptive_card(
                "That message sounds tense",
                "Want a calmer way to say the same thing? Tap to see Aura's suggestion.",
                accent="warning",
            )
        return result


def _parse_ts(ts: str | None) -> datetime:
    if not ts:
        return datetime.now()
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return datetime.now()
