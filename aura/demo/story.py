"""'A Week in the Life of Maya' — the narrative that powers Aura's demo.

Maya is a senior backend engineer. Her week starts calm, slides toward burnout under a tense
PR review, a late-night frustrated email, and a wall of back-to-back meetings, then recovers
once she acts on Aura's nudges. Seeding this story lets the entire product be experienced
end-to-end with no corporate credentials.

Run:  python -m aura.demo.story --seed
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta

from aura.emotion.text_model import analyze_text
from aura.interventions.engine import make_nudge
from aura.wellbeing import store
from aura.wellbeing.burnout import compute_burnout

# Each entry: (day_offset, hour, source, channel, text, meeting_load)
# day_offset counts back from "today" so the trend ends now.
SCRIPT = [
    # --- Mon: a good start ---
    (6, 9, "checkin", "terminal", "Fresh sprint, coffee's good, ready to ship the cache layer.", 1),
    (6, 11, "teams", "#payments", "Nice work on the migration script, that was clean.", 1),
    (6, 16, "commit", "payments-svc", "Add Redis cache for balance lookups", 0),

    # --- Tue: first friction ---
    (5, 10, "calendar", "calendar", "", 4),
    (5, 14, "codereview", "PR #482", "This whole approach is wrong, why would you not just reuse the existing client?", 0),
    (5, 18, "email", "lead@corp", "We are slipping on the deadline again and it is becoming a real problem.", 0),

    # --- Wed: meetings pile up ---
    (4, 9, "calendar", "calendar", "", 6),
    (4, 13, "teams", "#payments", "Sorry, still blocked on the staging env, this is frustrating.", 5),
    (4, 17, "codereview", "PR #485", "Tests are failing again. I don't have time for this.", 0),

    # --- Thu: the low point, after hours ---
    (3, 8, "calendar", "calendar", "", 5),
    (3, 12, "email", "pm@corp", "Honestly I'm exhausted and we keep adding scope. I can't keep up like this.", 0),
    (3, 22, "commit", "payments-svc", "hotfix prod again, so tired of this", 0),
    (3, 23, "checkin", "terminal", "drained, can't switch off, brain still racing about the outage", 0),

    # --- Fri: Maya acts on Aura's nudges, things ease ---
    (2, 9, "checkin", "terminal", "Took a real break and a walk. A bit clearer this morning.", 2),
    (2, 11, "teams", "#payments", "Thanks everyone for the help on the outage yesterday, appreciate it.", 2),
    (2, 15, "codereview", "PR #489", "Looks good overall. One small suggestion on naming, but happy to merge.", 0),

    # --- Sat: light, recovering ---
    (1, 11, "checkin", "terminal", "Logged off properly. Feeling more like myself.", 0),

    # --- Sun/today: steady ---
    (0, 10, "email", "team@corp", "Good week in the end. Excited to start the new feature on Monday.", 0),
]


def _ts(day_offset: int, hour: int) -> datetime:
    base = datetime.now().replace(minute=0, second=0, microsecond=0)
    return base - timedelta(days=day_offset, hours=base.hour - hour)


def seed_story() -> dict:
    """Reset the store and load Maya's week. Returns a small summary."""
    store.reset()
    for day_offset, hour, source, channel, text, meetings in SCRIPT:
        when = _ts(day_offset, hour)
        result = analyze_text(text) if text else _calendar_result(meetings)
        store.record_signal(
            source=source, result=result, channel=channel, text=text,
            after_hours=(hour < 8 or hour >= 19 or when.weekday() >= 5),
            meeting_load=meetings, created_at=when,
        )

    # Generate the nudge Maya would have seen at her worst moment.
    report = compute_burnout(store.recent_signals(7))
    suggestion = make_nudge(report)
    store.add_nudge(kind=suggestion.kind, title=suggestion.title, body=suggestion.body,
                    burnout=report.score, source=suggestion.source)

    return {
        "seeded_signals": len(SCRIPT),
        "current_burnout": report.as_dict(),
        "sample_nudge": suggestion.as_dict(),
    }


def _calendar_result(meetings: int):
    from aura.emotion.text_model import EmotionResult

    pressure = min(meetings / 6.0, 1.0)
    sentiment = -0.5 * pressure
    label = "fear" if sentiment < -0.3 else "neutral"
    return EmotionResult(label, pressure, {label: 1.0}, sentiment, "calendar")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Maya narrative demo")
    parser.add_argument("--seed", action="store_true", help="reset and seed the story")
    args = parser.parse_args()
    store.init_db()
    if args.seed or True:  # seeding is the only action
        summary = seed_story()
        print("Seeded 'A Week in the Life of Maya'.")
        print(f"  Signals: {summary['seeded_signals']}")
        b = summary["current_burnout"]
        print(f"  Current burnout: {b['score']}/100 ({b['band']})")
        print(f"  Sample nudge: {summary['sample_nudge']['title']}")


if __name__ == "__main__":
    main()
