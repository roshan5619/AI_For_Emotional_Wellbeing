"""Webhook + action endpoints for every integration surface."""
from __future__ import annotations

from fastapi import APIRouter

from aura.api.schemas import DigestRequest, DraftCheckRequest, WebhookPayload
from aura.integrations.calendar_adapter import CalendarAdapter
from aura.integrations.codereview import CodeReviewAdapter, CommitAdapter
from aura.integrations.email_adapter import EmailAdapter
from aura.integrations.slack import SlackAdapter
from aura.integrations.teams import TeamsAdapter

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.post("/teams/messages")
def teams_messages(payload: WebhookPayload) -> dict:
    """Bot Framework-style endpoint: analyze a Teams message, return a nudge card."""
    return TeamsAdapter().ingest(payload.model_dump()).as_dict()


@router.post("/slack/events")
def slack_events(payload: WebhookPayload) -> dict:
    data = payload.model_dump()
    # Honor Slack's URL verification handshake.
    if data.get("type") == "url_verification":
        return {"challenge": data.get("challenge")}
    return SlackAdapter().ingest(data).as_dict()


@router.post("/email/check-draft")
def email_check_draft(req: DraftCheckRequest) -> dict:
    """'Send or Soften': tone-check an outgoing email draft."""
    return EmailAdapter().check_draft(req.subject, req.body)


@router.post("/email/digest")
def email_digest(req: DigestRequest) -> dict:
    """Emotional-load digest for a batch of incoming emails."""
    return EmailAdapter().digest(req.messages)


@router.post("/calendar/day")
def calendar_day(payload: WebhookPayload) -> dict:
    return CalendarAdapter().ingest(payload.model_dump()).as_dict()


@router.post("/codereview/comment")
def codereview_comment(payload: WebhookPayload) -> dict:
    """Analyze a PR review comment and offer a softer rewrite if it reads harsh."""
    return CodeReviewAdapter().ingest(payload.model_dump()).as_dict()


@router.post("/commit")
def commit(payload: WebhookPayload) -> dict:
    return CommitAdapter().ingest(payload.model_dump()).as_dict()
