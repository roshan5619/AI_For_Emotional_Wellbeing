"""Code review & commit adapter — the dev-native differentiator.

Engineers leak (and absorb) a lot of emotion in PR review comments and commit messages. This
adapter analyzes that tone:

* harsh/negative review comments trigger a 'soften this review?' suggestion, and
* after-hours / weekend commit bursts feed the burnout model.

Connector-agnostic: a real GitHub/GitLab webhook only changes how the payload arrives.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from aura.integrations.base import Adapter, IngestResult
from aura.interventions.engine import soften_message


class CodeReviewAdapter(Adapter):
    source = "codereview"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        """Ingest a review comment. ``payload = {body, author, pr, timestamp}``."""
        text = payload.get("body", "")
        channel = payload.get("pr") or payload.get("repo", "")
        when = _parse_ts(payload.get("timestamp"))
        result = self._analyze_and_store(text, channel=channel, when=when)
        if result.sentiment < -0.3 or result.label in {"anger", "disgust"}:
            result.extra["coach"] = {
                "message": "This review comment may land harsher than intended.",
                "suggestion": soften_message(text, result.label),
            }
        return result


class CommitAdapter(Adapter):
    """Commit-message tone + after-hours commit detection."""

    source = "commit"

    def ingest(self, payload: dict[str, Any]) -> IngestResult:
        text = payload.get("message", "")
        channel = payload.get("repo", "")
        when = _parse_ts(payload.get("timestamp"))
        return self._analyze_and_store(text, channel=channel, when=when)


def _parse_ts(ts: str | None) -> datetime:
    if not ts:
        return datetime.now()
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return datetime.now()
