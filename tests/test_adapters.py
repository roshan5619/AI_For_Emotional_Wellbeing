from datetime import datetime

from aura.integrations.base import is_after_hours
from aura.integrations.calendar_adapter import CalendarAdapter
from aura.integrations.codereview import CodeReviewAdapter
from aura.integrations.email_adapter import EmailAdapter
from aura.integrations.teams import TeamsAdapter, build_adaptive_card


def test_is_after_hours():
    assert is_after_hours(datetime(2026, 6, 8, 23, 0))     # late night
    assert is_after_hours(datetime(2026, 6, 6, 12, 0))     # Saturday
    assert not is_after_hours(datetime(2026, 6, 8, 10, 0)) \
        if datetime(2026, 6, 8).weekday() < 5 else True


def test_teams_adapter_persists_and_cards_on_tense():
    res = TeamsAdapter().ingest(
        {"text": "this is broken again and it's ridiculous", "channel": "#payments"}
    )
    assert res.source == "teams"
    assert res.signal["id"] > 0
    assert "suggested_rewrite" in res.extra  # tense -> rewrite offered


def test_email_draft_check_flags_tense():
    out = EmailAdapter().check_draft("", "This is wrong and unacceptable, fix it now!")
    assert out["verdict"] == "soften"
    assert "suggestion" in out


def test_email_draft_check_passes_calm():
    out = EmailAdapter().check_draft("", "Thanks for the update, looks good to me!")
    assert out["verdict"] == "send"


def test_email_digest_summary():
    out = EmailAdapter().digest([
        {"from": "a", "subject": "great", "body": "thanks, awesome work"},
        {"from": "b", "subject": "issue", "body": "this is broken and frustrating again"},
    ])
    assert out["count"] == 2
    assert "needs_attention" in out


def test_codereview_coach_on_harsh_comment():
    res = CodeReviewAdapter().ingest(
        {"body": "this is wrong, why would you write it like this", "pr": "PR #1"}
    )
    assert res.source == "codereview"
    assert "coach" in res.extra


def test_calendar_meeting_load():
    res = CalendarAdapter().ingest({
        "date": "2026-06-08T09:00:00",
        "events": [{"start": "2026-06-08T09:00:00", "end": "2026-06-08T10:00:00",
                    "title": "standup"}] * 6,
    })
    assert res.meeting_load == 6
    assert res.extra["meeting_count"] == 6


def test_adaptive_card_shape():
    card = build_adaptive_card("Title", "Body")
    assert card["type"] == "AdaptiveCard"
    assert any(b.get("text") == "Title" for b in card["body"])
