"""Burnout-risk scoring and trend aggregation.

The burnout score (0-100, higher = more at risk) is a transparent weighted blend of signals
software professionals actually generate during a workday:

  * negative sentiment in their communications,
  * how harsh/negative their code-review comments read,
  * after-hours / weekend activity,
  * meeting overload,
  * sustained negativity streaks.

Everything is computed from persisted ``Signal`` rows so it is explainable and testable.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, List

from aura.wellbeing.models import Signal

# Relative contribution of each factor to the final score. Tunable, documented weights.
WEIGHTS = {
    "negativity": 38.0,     # overall negative sentiment of recent comms
    "review_tone": 22.0,    # harshness specifically in code review / commits
    "after_hours": 22.0,    # working outside healthy hours
    "meeting_load": 12.0,   # meeting overload
    "streak": 6.0,          # consecutive negative days
}


@dataclass
class BurnoutReport:
    score: float
    band: str                       # "calm" | "watch" | "elevated" | "high"
    factors: dict = field(default_factory=dict)
    drivers: List[str] = field(default_factory=list)  # human-readable top contributors

    def as_dict(self) -> dict:
        return {
            "score": round(self.score, 1),
            "band": self.band,
            "factors": {k: round(v, 1) for k, v in self.factors.items()},
            "drivers": self.drivers,
        }


def _band(score: float) -> str:
    if score >= 65:
        return "high"
    if score >= 45:
        return "elevated"
    if score >= 25:
        return "watch"
    return "calm"


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _negative_streak_days(signals: Iterable[Signal]) -> int:
    """Count trailing consecutive days whose average sentiment is negative."""
    by_day: dict = defaultdict(list)
    for s in signals:
        day = s.created_at.date()
        by_day[day].append(s.sentiment)
    if not by_day:
        return 0
    streak = 0
    for day in sorted(by_day, reverse=True):
        if sum(by_day[day]) / len(by_day[day]) < -0.1:
            streak += 1
        else:
            break
    return streak


def compute_burnout(signals: List[Signal]) -> BurnoutReport:
    """Compute a 0-100 burnout-risk score from recent signals."""
    if not signals:
        return BurnoutReport(0.0, "calm", {k: 0.0 for k in WEIGHTS}, [])

    n = len(signals)

    # 1) Negativity: average negative magnitude of sentiment across all comms.
    avg_sentiment = sum(s.sentiment for s in signals) / n
    negativity = _clamp(-avg_sentiment)  # only negative sentiment raises risk

    # 2) Review tone: how negative code-review / commit signals read.
    review = [s for s in signals if s.source in {"codereview", "commit"}]
    if review:
        review_neg = _clamp(-sum(s.sentiment for s in review) / len(review))
    else:
        review_neg = 0.0

    # 3) After-hours ratio.
    after_hours = sum(1 for s in signals if s.after_hours) / n

    # 4) Meeting load: peak meetings/day, saturating at 6.
    peak_meetings = max((s.meeting_load for s in signals), default=0)
    meeting_load = _clamp(peak_meetings / 6.0)

    # 5) Negative streak in days, saturating at 5.
    streak = _clamp(_negative_streak_days(signals) / 5.0)

    factors = {
        "negativity": negativity * WEIGHTS["negativity"],
        "review_tone": review_neg * WEIGHTS["review_tone"],
        "after_hours": after_hours * WEIGHTS["after_hours"],
        "meeting_load": meeting_load * WEIGHTS["meeting_load"],
        "streak": streak * WEIGHTS["streak"],
    }
    score = _clamp(sum(factors.values()), 0.0, 100.0)

    labels = {
        "negativity": "negative tone in messages",
        "review_tone": "harsh code-review comments",
        "after_hours": "working after hours",
        "meeting_load": "too many meetings",
        "streak": "several rough days in a row",
    }
    drivers = [labels[k] for k, _ in
               sorted(factors.items(), key=lambda kv: kv[1], reverse=True)
               if factors[k] > 4.0][:3]

    return BurnoutReport(score=score, band=_band(score), factors=factors, drivers=drivers)


def daily_trend(signals: List[Signal]) -> List[dict]:
    """Aggregate signals into a per-day average-sentiment + count series for charts."""
    by_day: dict = defaultdict(list)
    for s in signals:
        by_day[s.created_at.date()].append(s)
    out = []
    for day in sorted(by_day):
        day_sigs = by_day[day]
        out.append({
            "date": day.isoformat(),
            "avg_sentiment": round(sum(x.sentiment for x in day_sigs) / len(day_sigs), 3),
            "count": len(day_sigs),
            "burnout": compute_burnout(_signals_through(signals, day)).score,
        })
    return out


def _signals_through(signals: List[Signal], day) -> List[Signal]:
    return [s for s in signals if s.created_at.date() <= day]


def emotion_mix(signals: List[Signal]) -> dict:
    """Count of each dominant emotion label across signals (for the mood breakdown)."""
    mix: dict = defaultdict(int)
    for s in signals:
        mix[s.label] += 1
    return dict(mix)
