"""Central configuration for Aura.

All settings are environment-driven with safe defaults so the app runs out of the box
and fully offline. See ``.env.example``.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

try:  # optional: load a local .env if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings."""

    # Personalized-nudge LLM (optional)
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY") or None
    llm_model: str = os.getenv("AURA_LLM_MODEL", "claude-sonnet-4-6")

    # Storage
    db_url: str = os.getenv("AURA_DB_URL", "sqlite:///aura.db")
    store_raw_text: bool = _as_bool(os.getenv("AURA_STORE_RAW_TEXT"), default=False)

    # Emotion models
    text_emotion_model: str = os.getenv(
        "AURA_TEXT_MODEL", "j-hartmann/emotion-english-distilroberta-base"
    )
    # When true, skip the transformer and use the built-in lexicon classifier (fast, no
    # download). Useful for tests, CI, or air-gapped runs.
    disable_transformer: bool = _as_bool(os.getenv("AURA_DISABLE_TRANSFORMER"), default=False)

    # Well-being thresholds
    burnout_alert_threshold: float = float(
        os.getenv("AURA_BURNOUT_ALERT_THRESHOLD", "65")
    )

    @property
    def llm_enabled(self) -> bool:
        """True when a Claude key is configured; otherwise Aura uses offline templates."""
        return bool(self.anthropic_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
