"""Offline, rule-based intervention content.

These templates are the always-available fallback used whenever the Claude API is not
configured. They are intentionally warm, brief, and actionable.
"""
from __future__ import annotations

import random
from typing import Dict, List

# Nudge libraries keyed by intervention kind.
NUDGES: Dict[str, List[Dict[str, str]]] = {
    "break": [
        {"title": "Time for a micro-break",
         "body": "You've been heads-down for a while. Stand up, look out a window for "
                 "20 seconds, and take three slow breaths before the next task."},
        {"title": "Step away for two minutes",
         "body": "A short walk to refill your water resets your focus more than pushing "
                 "through. The code will still be here when you're back."},
    ],
    "reframe": [
        {"title": "A gentler way to read this",
         "body": "A tough message or review doesn't define your work. Try naming one "
                 "thing that's actually going fine right now — it widens the picture."},
        {"title": "Separate the bug from yourself",
         "body": "The failing build is a problem to solve, not a verdict on you. What's "
                 "the smallest next step you could take?"},
    ],
    "gratitude": [
        {"title": "One good thing",
         "body": "Before you close the laptop, jot down one thing that went well today — "
                 "a fix that landed, a teammate who helped, anything small."},
    ],
    "focus": [
        {"title": "Protect your focus block",
         "body": "Your calendar is packed back-to-back. Consider declining or shortening "
                 "one meeting and reclaiming 30 minutes of deep-work time."},
    ],
    "boundary": [
        {"title": "It's late — set it down",
         "body": "You're working well outside healthy hours. Whatever is open will be "
                 "clearer with rest. Try setting a hard stop for tonight."},
    ],
    "escalate": [
        {"title": "You don't have to carry this alone",
         "body": "The last stretch has been heavy. Reaching out to a trusted teammate, "
                 "manager, or your EAP isn't a weakness — it's good engineering of your "
                 "own well-being."},
    ],
    "checkin": [
        {"title": "How are you, really?",
         "body": "Take ten seconds: rate your energy 1-5 and name the feeling behind it. "
                 "Awareness is the first, smallest step."},
    ],
}


def pick_nudge(kind: str) -> Dict[str, str]:
    options = NUDGES.get(kind) or NUDGES["checkin"]
    return random.choice(options)


def soften_rewrite(text: str, label: str) -> str:
    """Very small heuristic rewrite used when no LLM is available.

    Softens common harsh phrasings so the offline path still produces a usable draft.
    """
    replacements = {
        "this is wrong": "I think this might need another look",
        "you didn't": "it looks like we didn't",
        "you broke": "this change seems to have broken",
        "obviously": "",
        "just": "",
        "asap": "when you get a chance",
        "again": "",
        "!": ".",
        "why would you": "I'm curious why we",
        "this makes no sense": "I'm having trouble following this part",
    }
    out = text
    for bad, good in replacements.items():
        out = out.replace(bad, good).replace(bad.capitalize(), good)
    prefix = "Thanks for putting this together. " if label in {"anger", "disgust"} else ""
    return (prefix + out.strip()).strip()
