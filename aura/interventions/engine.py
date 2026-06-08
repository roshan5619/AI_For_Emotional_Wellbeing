"""Intervention engine: chooses *what* to say and *how* to say it.

When ``ANTHROPIC_API_KEY`` is configured, Aura asks Claude to phrase nudges and rewrite tense
messages in a warm, personal voice. Without a key (or if the call fails), it falls back to the
offline templates in ``templates.py``. Either way the public functions return the same shapes,
so callers never need to branch on configuration.
"""
from __future__ import annotations

from dataclasses import dataclass

from aura.config import get_settings
from aura.interventions import templates
from aura.wellbeing.burnout import BurnoutReport


@dataclass
class Suggestion:
    kind: str
    title: str
    body: str
    source: str  # "claude" or "rule"

    def as_dict(self) -> dict:
        return {"kind": self.kind, "title": self.title, "body": self.body,
                "source": self.source}


# --------------------------------------------------------------------------- #
# Claude client (lazy, optional)
# --------------------------------------------------------------------------- #
def _claude_client():
    settings = get_settings()
    if not settings.llm_enabled:
        return None
    try:
        import anthropic

        return anthropic.Anthropic(api_key=settings.anthropic_api_key)
    except Exception:  # pragma: no cover - anthropic optional / network
        return None


def _claude_text(prompt: str, system: str, max_tokens: int = 400) -> str | None:
    client = _claude_client()
    if client is None:
        return None
    try:
        msg = client.messages.create(
            model=get_settings().llm_model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        parts = [b.text for b in msg.content if getattr(b, "type", None) == "text"]
        return "\n".join(parts).strip() or None
    except Exception:  # pragma: no cover - graceful fallback
        return None


# --------------------------------------------------------------------------- #
# Choosing the right intervention
# --------------------------------------------------------------------------- #
def choose_kind(report: BurnoutReport) -> str:
    """Map the current burnout picture to the most relevant intervention kind."""
    threshold = get_settings().burnout_alert_threshold
    if report.score >= threshold:
        return "escalate"
    drivers = report.drivers
    if "working after hours" in drivers:
        return "boundary"
    if "too many meetings" in drivers:
        return "focus"
    if "harsh code-review comments" in drivers:
        return "reframe"
    if "negative tone in messages" in drivers:
        return "reframe"
    if report.band in {"watch", "elevated"}:
        return "break"
    return "checkin"


_NUDGE_SYSTEM = (
    "You are Aura, a warm, concise well-being companion for software professionals. "
    "Write like a thoughtful peer, never clinical or preachy. Two or three sentences max. "
    "Offer one concrete, doable action. Never diagnose."
)


def make_nudge(report: BurnoutReport) -> Suggestion:
    """Produce a single intervention appropriate to the current burnout report."""
    kind = choose_kind(report)
    drivers = ", ".join(report.drivers) or "a generally heavy stretch"
    prompt = (
        f"My current burnout-risk score is {report.score:.0f}/100 ({report.band}). "
        f"The main drivers are: {drivers}. "
        f"Write a short, kind nudge of kind '{kind}' with a one-line title and a short body. "
        f"Return it as 'Title: ...' on the first line and the body on the next lines."
    )
    text = _claude_text(prompt, _NUDGE_SYSTEM)
    if text:
        title, body = _split_title_body(text)
        return Suggestion(kind=kind, title=title, body=body, source="claude")

    t = templates.pick_nudge(kind)
    return Suggestion(kind=kind, title=t["title"], body=t["body"], source="rule")


_REWRITE_SYSTEM = (
    "You rewrite tense workplace messages so they stay honest and direct but read calm, "
    "respectful, and collaborative. Keep the original intent and technical content. "
    "Return only the rewritten message, no preamble."
)


def soften_message(text: str, label: str) -> dict:
    """Return a calmer rewrite of a tense message plus the detected tone.

    Used by the email 'Send or Soften' check and the code-review tone coach.
    """
    rewrite = _claude_text(
        f"Rewrite this message to sound calmer and more collaborative while keeping its "
        f"meaning. The detected tone is '{label}'.\n\nMessage:\n{text}",
        _REWRITE_SYSTEM,
        max_tokens=500,
    )
    source = "claude"
    if not rewrite:
        rewrite = templates.soften_rewrite(text, label)
        source = "rule"
    return {"original": text, "rewrite": rewrite, "tone": label, "source": source}


def _split_title_body(text: str) -> tuple[str, str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return "A gentle check-in", text.strip()
    first = lines[0]
    if first.lower().startswith("title:"):
        title = first.split(":", 1)[1].strip()
        body = " ".join(lines[1:]).strip() or title
    else:
        title = first
        body = " ".join(lines[1:]).strip() or first
    return title[:160], body
