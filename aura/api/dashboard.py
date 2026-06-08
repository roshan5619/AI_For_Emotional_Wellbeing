"""Dashboard data + core analysis endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from aura.api.schemas import AnalyzeRequest
from aura.config import get_settings
from aura.emotion.text_model import analyze_text
from aura.interventions.engine import make_nudge
from aura.wellbeing import store
from aura.wellbeing.burnout import compute_burnout, daily_trend, emotion_mix

router = APIRouter(tags=["dashboard"])


@router.get("/api/health")
def health() -> dict:
    s = get_settings()
    return {"status": "ok", "llm_enabled": s.llm_enabled, "model": s.llm_model}


@router.post("/api/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    """Analyze a single piece of text (used by the dashboard journal/check-in box)."""
    result = analyze_text(req.text)
    store.record_signal(source="checkin", result=result,
                        channel="dashboard", text=req.text)
    return result.as_dict()


@router.get("/api/dashboard")
def dashboard(days: int = 7) -> dict:
    """Everything the front-end needs in one call."""
    signals = store.recent_signals(days)
    report = compute_burnout(signals)
    return {
        "burnout": report.as_dict(),
        "trend": daily_trend(signals),
        "emotion_mix": emotion_mix(signals),
        "signal_count": len(signals),
        "by_source": _by_source(signals),
        "recent_nudges": store.recent_nudges(10),
    }


@router.post("/api/nudge")
def nudge() -> dict:
    """Generate (and persist) a fresh nudge for the current state."""
    report = compute_burnout(store.recent_signals(7))
    suggestion = make_nudge(report)
    saved = store.add_nudge(
        kind=suggestion.kind, title=suggestion.title, body=suggestion.body,
        burnout=report.score, source=suggestion.source,
    )
    return {"burnout": report.as_dict(), "nudge": saved}


def _by_source(signals) -> dict:
    out: dict = {}
    for s in signals:
        out[s.source] = out.get(s.source, 0) + 1
    return out
