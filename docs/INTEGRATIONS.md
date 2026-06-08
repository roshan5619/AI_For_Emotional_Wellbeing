# Integrations

Every surface Aura listens on implements one contract:

```python
class Adapter(ABC):
    source: str
    def ingest(self, payload: dict) -> IngestResult: ...
```

`IngestResult` carries the detected `label`, `sentiment`, the persisted `signal`, and an
adapter-specific `extra` payload (e.g. an Adaptive Card or a suggested rewrite). The base class
provides `_analyze_and_store(...)` and `is_after_hours(...)`, so adding a real connector means
keeping the parsing and swapping the transport/auth.

All connectors below are **simulated** for local use; the HTTP endpoints accept the same shapes
a real webhook would post.

## Microsoft Teams — `aura/integrations/teams.py`
`POST /integrations/teams/messages` with a Bot Framework-style Activity:
```json
{"text": "this is broken again", "channel": "#payments", "timestamp": "2026-06-08T22:10:00Z"}
```
Returns the signal plus, for tense messages, a **suggested rewrite** and an **Adaptive Card**
(`build_adaptive_card`) a bot would post back. *Real version:* register a Bot Framework app +
messaging endpoint.

## Slack — `aura/integrations/slack.py`
`POST /integrations/slack/events` with a Slack Events `event_callback` (handles the
`url_verification` handshake). Returns **Block Kit** nudge blocks for tense messages.
*Real version:* Slack Events API + bot token.

## Email — `aura/integrations/email_adapter.py`
- `POST /integrations/email/check-draft` — **Send or Soften**: returns `verdict` (`send` /
  `soften`), detected tone, and a calmer rewrite when needed.
- `POST /integrations/email/digest` — emotional-load summary over a batch of messages.
*Real version:* Gmail API / Microsoft Graph for fetch + send.

## Calendar — `aura/integrations/calendar_adapter.py`
`POST /integrations/calendar/day` with `{"date": ..., "events": [{start, end, title}]}`.
Computes meeting count, back-to-back stretches, and after-hours events; records a load signal.
*Real version:* Google Calendar API / Microsoft Graph.

## Code review & commits — `aura/integrations/codereview.py`
- `POST /integrations/codereview/comment` — analyzes a PR comment; harsh tone returns a
  **coach** payload with a softened rewrite.
- `POST /integrations/commit` — commit-message tone + after-hours commit detection.
*Real version:* GitHub/GitLab webhooks.

## Terminal — `aura/integrations/cli.py`
```bash
python -m aura.integrations.cli check-in "drained, too many meetings"
python -m aura.integrations.cli status
python -m aura.integrations.cli nudge
```

## Voice — `aura/emotion/voice_model.py`
Train a RandomForest from a RAVDESS folder (`train_from_ravdess`) and `predict(model, wav)` for
a spoken check-in. librosa is imported lazily so the rest of Aura runs without audio deps.

---

### Adding a new surface
1. Subclass `Adapter`, set `source`, implement `ingest`.
2. Use `self._analyze_and_store(text, channel=..., when=...)` for text surfaces.
3. Add a thin router in `aura/api/integrations_routes.py`.
That's it — burnout scoring, the dashboard, and nudges pick it up automatically.
