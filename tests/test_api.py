from fastapi.testclient import TestClient

from aura.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analyze_endpoint():
    r = client.post("/api/analyze", json={"text": "thanks, great job everyone"})
    assert r.status_code == 200
    assert "label" in r.json()


def test_dashboard_endpoint():
    r = client.get("/api/dashboard")
    assert r.status_code == 200
    body = r.json()
    assert "burnout" in body and "trend" in body


def test_teams_webhook():
    r = client.post("/integrations/teams/messages",
                    json={"text": "this is broken again, so frustrating"})
    assert r.status_code == 200
    assert r.json()["source"] == "teams"


def test_email_check_draft_endpoint():
    r = client.post("/integrations/email/check-draft",
                    json={"subject": "", "body": "this is unacceptable, fix it now"})
    assert r.status_code == 200
    assert r.json()["verdict"] in {"soften", "send"}


def test_demo_seed_and_dashboard():
    r = client.post("/api/demo/seed")
    assert r.status_code == 200
    assert r.json()["seeded_signals"] > 0
    d = client.get("/api/dashboard").json()
    assert d["signal_count"] > 0
