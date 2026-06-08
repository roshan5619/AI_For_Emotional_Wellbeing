"""Pydantic request/response schemas for the API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    text: str = Field(..., description="Text to analyze for emotion.")


class DraftCheckRequest(BaseModel):
    subject: str = ""
    body: str = Field(..., description="Email body to tone-check before sending.")


class DigestRequest(BaseModel):
    messages: list[dict[str, Any]] = Field(default_factory=list)


class WebhookPayload(BaseModel):
    """Generic passthrough payload for integration webhooks (Teams/Slack/etc.)."""

    model_config = {"extra": "allow"}
