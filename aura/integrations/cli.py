"""Aura terminal companion.

A quick mood pulse without leaving the shell — handy for engineers who live in the terminal.

    python -m aura.integrations.cli check-in "shipped the fix, feeling good"
    python -m aura.integrations.cli status
    python -m aura.integrations.cli nudge
"""
from __future__ import annotations

import argparse
import sys

# Make emoji/UTF-8 output safe on Windows consoles (cp1252) and other terminals.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from aura.emotion.text_model import analyze_text
from aura.integrations.base import Adapter, IngestResult
from aura.interventions.engine import make_nudge
from aura.wellbeing import store
from aura.wellbeing.burnout import compute_burnout


class CLIAdapter(Adapter):
    source = "checkin"

    def ingest(self, payload):  # noqa: D102
        return self._analyze_and_store(payload.get("text", ""), channel="terminal")


_BARS = {"calm": "🟢", "watch": "🟡", "elevated": "🟠", "high": "🔴"}


def _status_report() -> str:
    report = compute_burnout(store.recent_signals(7))
    bar = _BARS.get(report.band, "⚪")
    lines = [f"{bar}  Burnout risk: {report.score:.0f}/100  ({report.band})"]
    if report.drivers:
        lines.append("   Top drivers: " + ", ".join(report.drivers))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aura", description="Aura terminal companion")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("check-in", help="log how you're feeling")
    p_in.add_argument("text", nargs="*", help="free-text check-in")

    sub.add_parser("status", help="show current burnout risk")
    sub.add_parser("nudge", help="get a well-being nudge")

    args = parser.parse_args(argv)
    store.init_db()

    if args.cmd == "check-in":
        text = " ".join(args.text) or input("How are you, really? ")
        res: IngestResult = CLIAdapter().ingest({"text": text})
        r = analyze_text(text)
        print(f"\n💜 Logged. Detected mood: {r.label} (sentiment {r.sentiment:+.2f})\n")
        print(_status_report())
    elif args.cmd == "status":
        print(_status_report())
    elif args.cmd == "nudge":
        report = compute_burnout(store.recent_signals(7))
        s = make_nudge(report)
        print(f"\n💜 {s.title}\n   {s.body}\n   (via {s.source})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
