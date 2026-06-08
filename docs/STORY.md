# A Week in the Life of Maya

Aura's demo is a story, because burnout *is* a story — it builds across a week, not a moment.
Maya is a senior backend engineer on a payments team. Seeding the demo
(`python -m aura.demo.story --seed`, or the dashboard button) replays her week as real signals
so every part of the product lights up.

| Day | What happens | What Aura sees |
| --- | --- | --- |
| **Mon** | Fresh sprint, a clean migration, a kind Teams message | Positive sentiment, calm |
| **Tue** | First friction: a blunt PR review, a "we're slipping again" email | Negative review tone appears |
| **Wed** | Six back-to-back meetings, a blocked staging env, failing tests | Meeting overload + frustration |
| **Thu** | The low point — "I'm exhausted, I can't keep up", a 10 pm hotfix, a midnight check-in | After-hours + negative streak; **burnout peaks** |
| **Fri** | Maya takes a real break, thanks the team, leaves a kind review | Sentiment turns; risk eases |
| **Sat** | Logs off properly | Recovering |
| **Sun** | "Good week in the end. Excited for Monday." | Calm |

## The arc on the dashboard
- The **burnout gauge** climbs from `calm` into `watch`/`elevated` around Wed–Thu, then settles.
- The **7-day trend** shows risk rising and average sentiment dipping mid-week, both recovering.
- The **mood weather** turns from ☀️ to 🌧️ and back.
- The **drivers** list names *why*: harsh code-review comments, working after hours, too many
  meetings.
- Aura logs the **nudge** Maya needed at her worst moment (e.g. *"Protect your focus block"* or,
  past the alert threshold, a gentle *"you don't have to carry this alone"*).

## Why it matters
Maya's week is fictional but every signal type is real and comes from where engineers already
work. The same pipeline that replays her story runs on live signals the moment you connect a
real Teams/email/calendar/code-review source — the story is just the product, demonstrated.
