from aura.interventions import templates
from aura.interventions.engine import choose_kind, make_nudge, soften_message
from aura.wellbeing.burnout import BurnoutReport


def test_choose_kind_escalates_when_high():
    report = BurnoutReport(80, "high", {}, ["working after hours"])
    assert choose_kind(report) == "escalate"


def test_choose_kind_boundary_for_after_hours():
    report = BurnoutReport(40, "watch", {}, ["working after hours"])
    assert choose_kind(report) == "boundary"


def test_make_nudge_offline_uses_templates():
    report = BurnoutReport(50, "elevated", {}, ["too many meetings"])
    s = make_nudge(report)
    assert s.source == "rule"          # no API key in tests
    assert s.title and s.body


def test_soften_message_offline():
    out = soften_message("this is wrong, why would you do it like this", "anger")
    assert out["source"] == "rule"
    assert out["rewrite"] != out["original"]


def test_templates_cover_all_kinds():
    for kind in ["break", "reframe", "gratitude", "focus", "boundary", "escalate", "checkin"]:
        n = templates.pick_nudge(kind)
        assert "title" in n and "body" in n
