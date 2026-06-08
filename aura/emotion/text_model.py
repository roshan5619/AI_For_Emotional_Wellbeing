"""Text emotion analysis.

Unlike the original research scripts (which trained a classifier on every run), Aura uses a
ready-trained transformer at runtime: accurate, instant, and offline once cached. The model
is loaded lazily and cached as a singleton so importing this module is cheap.

If transformers/torch are unavailable or the model can't be loaded (e.g. no network on first
run), Aura degrades gracefully to a transparent lexicon-based classifier so the product keeps
working.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Dict

from aura.config import get_settings

# Canonical emotion vocabulary Aura reasons about everywhere downstream.
EMOTIONS = ["joy", "sadness", "anger", "fear", "disgust", "surprise", "neutral"]

# Per-emotion valence used to collapse a distribution into a single sentiment in [-1, 1].
_VALENCE: Dict[str, float] = {
    "joy": 1.0,
    "surprise": 0.3,
    "neutral": 0.0,
    "sadness": -0.8,
    "fear": -0.7,
    "disgust": -0.7,
    "anger": -1.0,
}


@dataclass
class EmotionResult:
    """Outcome of analyzing a single piece of text."""

    label: str
    score: float                      # confidence of the top label, 0..1
    distribution: Dict[str, float] = field(default_factory=dict)
    sentiment: float = 0.0            # valence in [-1, 1]
    source: str = "transformer"       # "transformer" or "lexicon"

    @property
    def is_negative(self) -> bool:
        return self.sentiment < -0.2

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "score": round(self.score, 4),
            "sentiment": round(self.sentiment, 4),
            "distribution": {k: round(v, 4) for k, v in self.distribution.items()},
            "source": self.source,
        }


def _sentiment_from_distribution(dist: Dict[str, float]) -> float:
    return round(sum(_VALENCE.get(e, 0.0) * p for e, p in dist.items()), 4)


# --------------------------------------------------------------------------- #
# Transformer backend (preferred)
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=1)
def _load_pipeline():
    """Load the HF emotion pipeline once. Returns None if unavailable or disabled."""
    if get_settings().disable_transformer:
        return None
    try:
        from transformers import pipeline

        clf = pipeline(
            "text-classification",
            model=get_settings().text_emotion_model,
            top_k=None,  # return the full distribution
        )
        return clf
    except Exception:  # pragma: no cover - depends on env/network
        return None


def _normalize_label(raw: str) -> str:
    raw = raw.lower().strip()
    # The default model emits "joy/sadness/anger/fear/disgust/surprise/neutral" already.
    return raw if raw in EMOTIONS else "neutral"


# --------------------------------------------------------------------------- #
# Lexicon fallback (always available, no dependencies)
# --------------------------------------------------------------------------- #
_LEXICON: Dict[str, list[str]] = {
    "anger": ["angry", "furious", "annoyed", "frustrated", "unacceptable", "ridiculous",
              "again", "broken", "stupid", "hate", "wtf", "seriously", "blocked",
              "wrong", "why would you", "makes no sense", "no sense", "fix it now",
              "don't have time"],
    "sadness": ["sad", "tired", "exhausted", "drained", "lonely", "overwhelmed",
                "burned out", "hopeless", "stuck", "behind", "sorry"],
    "fear": ["worried", "anxious", "nervous", "scared", "afraid", "deadline", "risk",
             "urgent", "asap", "panic"],
    "joy": ["thanks", "great", "awesome", "love", "happy", "excited", "nice", "good job",
            "appreciate", "shipped", "fixed", "resolved"],
    "disgust": ["disgusting", "gross", "messy", "spaghetti", "garbage", "awful"],
    "surprise": ["wow", "unexpected", "suddenly", "whoa", "surprised"],
}


def _lexicon_analyze(text: str) -> EmotionResult:
    low = f" {text.lower()} "
    scores = {e: 0.0 for e in EMOTIONS}
    for emotion, words in _LEXICON.items():
        for w in words:
            if w in low:
                scores[emotion] += 1.0
    total = sum(scores.values())
    if total == 0:
        scores["neutral"] = 1.0
        total = 1.0
    dist = {e: s / total for e, s in scores.items()}
    label = max(dist, key=dist.get)
    return EmotionResult(
        label=label,
        score=dist[label],
        distribution=dist,
        sentiment=_sentiment_from_distribution(dist),
        source="lexicon",
    )


def analyze_text(text: str) -> EmotionResult:
    """Classify the dominant emotion in ``text`` and derive a sentiment valence.

    Tries the transformer model first, falling back to a lexicon classifier so callers can
    always rely on a result.
    """
    text = (text or "").strip()
    if not text:
        return EmotionResult("neutral", 1.0, {"neutral": 1.0}, 0.0, "empty")

    clf = _load_pipeline()
    if clf is not None:
        try:
            raw = clf(text[:512])
            # pipeline(top_k=None) -> [[{label, score}, ...]]
            rows = raw[0] if isinstance(raw, list) and raw and isinstance(raw[0], list) else raw
            dist = {e: 0.0 for e in EMOTIONS}
            for row in rows:
                dist[_normalize_label(row["label"])] += float(row["score"])
            label = max(dist, key=dist.get)
            return EmotionResult(
                label=label,
                score=dist[label],
                distribution=dist,
                sentiment=_sentiment_from_distribution(dist),
                source="transformer",
            )
        except Exception:  # pragma: no cover - fall through to lexicon
            pass

    return _lexicon_analyze(text)
