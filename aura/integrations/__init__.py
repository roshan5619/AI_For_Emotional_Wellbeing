"""Integration adapters — the surfaces where Aura meets engineers at work.

Every surface (Teams, Slack, email, calendar, code review, terminal, voice) implements the
same :class:`~aura.integrations.base.Adapter` contract, so adding a real connector later is a
drop-in: keep the parsing, swap the transport.
"""
