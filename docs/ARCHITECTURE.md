# Architecture

Aura is a small, layered Python application. Each layer is independently testable and the data
flows in one direction: a **signal** comes in from an integration surface, gets **analyzed**,
**persisted**, **scored**, and may trigger an **intervention**.

```
 Integration surface            Engine                         Output
 ───────────────────            ──────                         ──────
 Teams / Slack ─┐
 Email          │   analyze_text()        compute_burnout()    dashboard
 Calendar       ├──▶ (emotion) ──▶ store ──▶ (wellbeing) ──▶    nudges / cards
 Code review    │                  (SQLite)                     tone rewrites
 Terminal / Voice ┘                                  make_nudge() (interventions)
```

## Layers

### `aura.emotion`
- **`text_model.analyze_text(text)`** → `EmotionResult(label, score, distribution, sentiment,
  source)`. Prefers a ready-trained transformer
  (`j-hartmann/emotion-english-distilroberta-base`); falls back to a transparent lexicon
  classifier if transformers/torch/network are unavailable or `AURA_DISABLE_TRANSFORMER=1`.
  Sentiment is a valence in `[-1, 1]` derived from the emotion distribution.
- **`voice_model`** — librosa MFCC features + RandomForest, refactored from the original
  research script for reuse (train-on-demand from a RAVDESS folder).

### `aura.wellbeing`
- **`models`** — `Signal` and `Nudge` ORM tables.
- **`store`** — engine/session management and helpers (`record_signal`, `add_nudge`,
  `recent_signals`, `recent_nudges`, `reset`). Honors the `AURA_STORE_RAW_TEXT` privacy flag.
- **`burnout.compute_burnout(signals)`** → `BurnoutReport(score, band, factors, drivers)`.

#### The burnout score (0–100)
A weighted blend, intentionally explainable:

| Factor | Weight | Source signal |
| --- | --- | --- |
| `negativity` | 38 | average negative sentiment across all comms |
| `review_tone` | 22 | negativity specifically in `codereview` / `commit` signals |
| `after_hours` | 22 | share of signals outside Mon–Fri 08:00–19:00 |
| `meeting_load` | 12 | peak meetings/day (saturates at 6) |
| `streak` | 6 | consecutive negative days (saturates at 5) |

Bands: `calm` (<25), `watch` (25–44), `elevated` (45–64), `high` (≥65). The report also exposes
the **top human-readable drivers**, which the dashboard and the intervention engine both use.

### `aura.interventions`
- **`engine.make_nudge(report)`** picks the most relevant intervention *kind* from the burnout
  drivers (`escalate`, `boundary`, `focus`, `reframe`, `break`, `checkin`) and phrases it. When
  `ANTHROPIC_API_KEY` is set it asks Claude (`AURA_LLM_MODEL`, default `claude-sonnet-4-6`) for
  a warm, concrete message; otherwise it uses `templates.py`. Same return shape either way.
- **`engine.soften_message(text, label)`** powers the email/code-review tone coach.

### `aura.integrations`
Every surface subclasses **`base.Adapter`** and implements `ingest(payload) -> IngestResult`.
The base class provides `_analyze_and_store(...)` and the `is_after_hours(...)` helper, so a new
surface is mostly payload parsing. See [INTEGRATIONS.md](INTEGRATIONS.md).

### `aura.api` + `aura.main`
FastAPI routers expose the engines over HTTP and mount the static dashboard. `main.py` wires the
routers, the demo seed/reset endpoints, and serves `web/index.html`.

## Configuration
All via environment (see `.env.example`): `ANTHROPIC_API_KEY`, `AURA_LLM_MODEL`, `AURA_DB_URL`,
`AURA_STORE_RAW_TEXT`, `AURA_BURNOUT_ALERT_THRESHOLD`, `AURA_TEXT_MODEL`,
`AURA_DISABLE_TRANSFORMER`. Settings are read once via `config.get_settings()`.

## Testing
`tests/` runs fully offline (`AURA_DISABLE_TRANSFORMER=1`, no API key, temp SQLite per test) so
the suite is fast and deterministic and never downloads a model.
