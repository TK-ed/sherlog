"""Helpers for attaching compact evidence snippets to anomaly reports."""

from datetime import datetime

from sherlog.parsers.base import LogEvent


def format_event_evidence(event: LogEvent) -> dict:
    """Convert a LogEvent into a serializable evidence snippet."""
    return {
        "timestamp": event.timestamp,
        "service": event.service,
        "level": event.level,
        "message": event.message,
        "raw": event.raw,
    }


def events_between(
    events: list[LogEvent],
    start: datetime,
    end: datetime,
    *,
    service: str | None = None,
    levels: set[str] | None = None,
    limit: int = 5,
) -> list[dict]:
    """Return formatted evidence events inside a time window."""
    matches = []
    for event in sorted(events, key=lambda e: e.timestamp or datetime.max):
        if event.timestamp is None or event.timestamp < start or event.timestamp > end:
            continue
        if service is not None and event.service != service:
            continue
        if levels is not None and event.level not in levels:
            continue
        matches.append(format_event_evidence(event))
        if len(matches) >= limit:
            break
    return matches


def nearest_events(
    events: list[LogEvent],
    target: datetime,
    *,
    service: str | None = None,
    levels: set[str] | None = None,
    limit: int = 5,
) -> list[dict]:
    """Return formatted evidence events closest to a target timestamp."""
    candidates = []
    for event in events:
        if event.timestamp is None:
            continue
        if service is not None and event.service != service:
            continue
        if levels is not None and event.level not in levels:
            continue
        candidates.append(event)

    candidates.sort(key=lambda e: abs((e.timestamp - target).total_seconds()))
    return [format_event_evidence(event) for event in candidates[:limit]]
