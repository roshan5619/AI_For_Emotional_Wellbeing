"""Email adapter — 'Send or Soften' and the inbox emotional-load digest.

Two flows software professionals will actually feel:

* ``check_draft`` — before an email goes out, flag if it reads angry/frustrated and offer a
  calmer rewrite (Claude when available, heuristic otherwise).
* ``digest`` — summarize the emotional load of a batch of incoming messages so a full inbox
  isn't a wall of invisible stress.

Connector is mailbox-agnostic; a real Gmail/Outlook adapter only replaces how messages are
fetched/sent.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from aura.emotion.text_model import analyze_text
from aura.integrations.base import Adapter, IngestResult
from aura.interventions.engine import soften_message


class EmailAdapter(Adapter):
    source = "email"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        """Ingest a received email as a signal (used by the digest / story seeder)."""
        text = f"{payload.get('subject', '')}. {payload.get('body', '')}".strip(". ")
        channel = payload.get("from", "")
        when = _parse_ts(payload.get("timestamp"))
        return self._analyze_and_store(text, channel=channel, when=when)

    def check_draft(self, subject: str, body: str) -> dict:
        """'Send or Soften': analyze an outgoing draft and advise."""
        text = f"{subject}. {body}".strip(". ")
        result = analyze_text(text)
        tense = result.sentiment < -0.25 or result.label in {"anger", "disgust"}
        out: dict[str, Any] = {
            "tone": result.label,
            "sentiment": round(result.sentiment, 3),
            "verdict": "soften" if tense else "send",
            "message": (
                "This email reads as tense — consider softening before sending."
                if tense else
                "Tone looks fine. Good to send."
            ),
        }
        if tense:
            out["suggestion"] = soften_message(body, result.label)
        return out

    def digest(self, messages: list[dict]) -> dict:
        """Summarize emotional load across a batch of incoming messages."""
        analyzed = []
        for m in messages:
            text = f"{m.get('subject', '')}. {m.get('body', '')}".strip(". ")
            r = analyze_text(text)
            analyzed.append({
                "from": m.get("from", ""),
                "subject": m.get("subject", ""),
                "tone": r.label,
                "sentiment": round(r.sentiment, 3),
            })
        if analyzed:
            avg = round(sum(a["sentiment"] for a in analyzed) / len(analyzed), 3)
            heavy = [a for a in analyzed if a["sentiment"] < -0.3]
        else:
            avg, heavy = 0.0, []
        return {
            "count": len(analyzed),
            "avg_sentiment": avg,
            "needs_attention": heavy,
            "items": analyzed,
            "summary": (
                f"{len(heavy)} of {len(analyzed)} messages read as emotionally heavy."
                if analyzed else "Inbox is empty."
            ),
        }


def _parse_ts(ts: str | None) -> datetime:
    if not ts:
        return datetime.now()
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return datetime.now()
