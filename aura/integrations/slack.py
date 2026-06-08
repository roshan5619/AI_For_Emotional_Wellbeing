"""Slack adapter.

Demonstrates the adapter abstraction generalizing beyond Teams: it parses a Slack
``event_callback`` (message event) payload and produces Block Kit nudge blocks. Simulated
connector; real use only needs Slack Events API verification + a bot token.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from aura.integrations.base import Adapter, IngestResult
from aura.interventions.engine import soften_message


def build_blocks(title: str, body: str) -> list[dict]:
    """Return Slack Block Kit blocks for a nudge."""
    return [
        {"type": "section",
         "text": {"type": "mrkdwn", "text": f"💜 *Aura* — {title}\n{body}"}},
        {"type": "actions", "elements": [
            {"type": "button", "text": {"type": "plain_text", "text": "Thanks 🙏"},
             "value": "ack"},
        ]},
    ]


class SlackAdapter(Adapter):
    source = "slack"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        event = payload.get("event", payload)
        text = event.get("text", "")
        channel = event.get("channel", "")
        when = _parse_ts(event.get("ts"))
        result = self._analyze_and_store(text, channel=channel, when=when)
        if result.sentiment < -0.3:
            result.extra["suggested_rewrite"] = soften_message(text, result.label)
            result.extra["blocks"] = build_blocks(
                "That message sounds tense",
                "Want a calmer rewrite? Aura has a suggestion ready.",
            )
        return result


def _parse_ts(ts: str | None) -> datetime:
    try:
        return datetime.fromtimestamp(float(ts)) if ts else datetime.now()
    except Exception:
        return datetime.now()
