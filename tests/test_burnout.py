from datetime import datetime, timedelta

from aura.wellbeing.burnout import compute_burnout, daily_trend
from aura.wellbeing.models import Signal


def _sig(sentiment, *, source="teams", after_hours=False, meeting_load=0, days_ago=0,
         label="neutral"):
    return Signal(
        source=source, channel="", label=label, sentiment=sentiment, score=0.9,
        after_hours=after_hours, meeting_load=meeting_load,
        created_at=datetime.now() - timedelta(days=days_ago),
    )


def test_no_signals_is_calm():
    r = compute_burnout([])
    assert r.score == 0.0
    assert r.band == "calm"


def test_positive_signals_stay_low():
    sigs = [_sig(0.8, label="joy") for _ in range(5)]
    r = compute_burnout(sigs)
    assert r.band == "calm"


def test_negative_after_hours_raises_score():
    sigs = [_sig(-0.9, after_hours=True, days_ago=i) for i in range(4)]
    r = compute_burnout(sigs)
    assert r.score > 40
    assert r.band in {"elevated", "high"}


def test_harsh_reviews_surface_as_driver():
    sigs = [_sig(-0.9, source="codereview") for _ in range(3)]
    r = compute_burnout(sigs)
    assert "harsh code-review comments" in r.drivers


def test_meeting_overload_contributes():
    sigs = [_sig(-0.1, meeting_load=6)]
    r = compute_burnout(sigs)
    assert r.factors["meeting_load"] > 0


def test_daily_trend_has_one_entry_per_day():
    sigs = [_sig(-0.5, days_ago=0), _sig(-0.5, days_ago=1), _sig(0.2, days_ago=1)]
    trend = daily_trend(sigs)
    assert len(trend) == 2
    assert all("burnout" in t and "avg_sentiment" in t for t in trend)
