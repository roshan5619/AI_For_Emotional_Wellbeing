# 💜 Aura — Emotional Well-being Companion for Software Professionals

> Aura reads the *emotional weather* of your workday — across chat, email, calendar, code
> review, and the terminal — tracks your burnout risk over time, and nudges you, gently,
> before a hard week becomes a hard month.

Burnout in software teams rarely announces itself. It hides in terse Teams replies, an 11 pm
"fix it now" email, a wall of back-to-back meetings, and code-review comments that land
harsher than intended. Aura listens to those everyday signals (privately, on your machine),
turns them into a single, explainable **burnout-risk score**, and responds with warm,
actionable interventions — including real-time **tone coaching** before you hit send.

This project began as a set of emotion-classification experiments (preserved in
[`research/`](research/)) and grew into a full, runnable product.

---

## Why it's different

Most well-being apps are a separate thing you have to *remember* to open. Aura meets engineers
**where they already work** and even understands **developer-native** signals most tools ignore:

| Surface | What Aura does |
| --- | --- |
| 💬 **MS Teams / Slack** | Detects tense messages, offers a calmer rewrite, sends Adaptive Card / Block Kit well-being nudges |
| ✉️ **Email** | "**Send or Soften**" tone-check on outgoing drafts + an inbox **emotional-load digest** |
| 📅 **Calendar** | Meeting overload, back-to-back stretches, and after-hours events feed the burnout score |
| 🔀 **Code review & commits** | Flags harsh PR comments ("soften this?") and after-hours commit spikes — *the differentiator* |
| 🖥️ **Terminal (CLI)** | `aura check-in`, `aura status`, `aura nudge` without leaving the shell |
| 🎙️ **Voice** | Optional spoken daily check-in (RAVDESS-trained voice model) |

Every surface is built behind a single adapter contract, so swapping a simulated connector for
a real OAuth one is a drop-in change. See [`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md).

---

## Quickstart

```bash
# 1. (optional) create a virtual env
python -m venv .venv && .venv\Scripts\activate        # Windows
# source .venv/bin/activate                            # macOS/Linux

# 2. install
pip install -r requirements.txt

# 3. (optional) configure — Aura runs fully offline without this
copy .env.example .env                                  # set ANTHROPIC_API_KEY for richer nudges

# 4. run
uvicorn aura.main:app --reload
```

Open **http://127.0.0.1:8000**, then click **“Load Maya's week”** to populate the dashboard
with the built-in narrative (below) and explore the burnout gauge, trend, mood weather, tone
coach, and nudges.

> **First run note:** the text emotion model downloads once (~300 MB) from Hugging Face. No
> network? Set `AURA_DISABLE_TRANSFORMER=1` and Aura uses a built-in lexicon classifier.

---

## The story: *A Week in the Life of Maya*

Aura ships with a seeded narrative so the whole product works end-to-end **with zero corporate
credentials**. Maya is a senior backend engineer whose week slides toward burnout — a tense PR
review, a late-night frustrated email, six back-to-back meetings — then recovers once she acts
on Aura's nudges. Seed it from the dashboard button or:

```bash
python -m aura.demo.story --seed
```

Full arc in [`docs/STORY.md`](docs/STORY.md).

---

## Try the integrations (simulated connectors)

```bash
# Teams message tone analysis + nudge card
curl -X POST http://127.0.0.1:8000/integrations/teams/messages \
  -H "Content-Type: application/json" \
  -d '{"text":"this is broken again, so frustrating","channel":"#payments"}'

# Email "Send or Soften" tone check
curl -X POST http://127.0.0.1:8000/integrations/email/check-draft \
  -H "Content-Type: application/json" \
  -d '{"subject":"re: deploy","body":"This is wrong, why would you do it like this?"}'

# Terminal companion
python -m aura.integrations.cli check-in "shipped the fix, feeling good"
python -m aura.integrations.cli status
```

Interactive API docs are at **http://127.0.0.1:8000/docs**.

---

## How the burnout score works

A transparent, weighted blend of signals you actually generate during a workday — negative
sentiment in comms, harshness in code review, after-hours activity, meeting overload, and
sustained negativity streaks. It's explainable on purpose (you can see the top drivers), and
fully unit-tested. Details in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Privacy

Aura is **local-first**. Data lives in a SQLite file on your machine. By default it stores only
emotion *scores*, never raw message text (`AURA_STORE_RAW_TEXT=false`). The Claude API is
**optional** — without a key, Aura generates nudges and rewrites from built-in templates and
never makes a network call beyond the one-time model download.

---

## Project layout

```
aura/            FastAPI app + engines
  emotion/       text (transformer + lexicon fallback) and voice models
  wellbeing/     SQLite store + burnout scoring
  interventions/ Claude-powered nudges with offline fallback
  integrations/  Teams, Slack, email, calendar, code review, CLI adapters
  api/           HTTP routers
  demo/          "Week in the Life of Maya" seeder
web/             lightweight Chart.js dashboard
tests/           pytest suite (offline, no model download)
research/        the original emotion-classification experiments
docs/            architecture, integrations, and the story
```

---

## Development

```bash
pytest                       # full suite (offline)
AURA_DISABLE_TRANSFORMER=1 pytest   # explicit offline (default in tests anyway)
```

## Roadmap

Real OAuth connectors (Teams Bot Framework, Gmail/Outlook, Google/Outlook Calendar), a VS Code
extension, and multi-user hosting — all enabled by the existing adapter interface.
