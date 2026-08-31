"""Find repeated error patterns for incident postmortem reports."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

from sherlog.parsers.base import LogEvent

ERROR_LEVELS = {"ERROR", "CRITICAL", "FATAL"}
_UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
_HEX_RE = re.compile(r"\b0x[0-9a-f]+\b", re.I)
_NUMBER_RE = re.compile(r"\b\d+\b")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class ErrorPattern:
    """A repeated normalized error message."""

    message: str
    count: int
    services: tuple[str, ...]
    first_seen: datetime | None
    last_seen: datetime | None
    example: str


def normalize_message(message: str) -> str:
    """Normalize variable-heavy log messages so similar errors group together."""
    text = message.lower()
    text = _UUID_RE.sub("<uuid>", text)
    text = _HEX_RE.sub("<hex>", text)
    text = _NUMBER_RE.sub("<num>", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text


def top_error_patterns(events: list[LogEvent], limit: int = 10) -> list[ErrorPattern]:
    """Return the most frequent normalized error messages."""
    grouped: dict[str, list[LogEvent]] = defaultdict(list)

    for event in events:
        if event.level not in ERROR_LEVELS:
            continue
        key = normalize_message(event.message)
        if key:
            grouped[key].append(event)

    counts = Counter({key: len(value) for key, value in grouped.items()})
    patterns = []

    for key, count in counts.most_common(limit):
        matches = sorted(grouped[key], key=lambda e: e.timestamp or datetime.max)
        timestamps = [event.timestamp for event in matches if event.timestamp is not None]
        services = tuple(sorted({event.service for event in matches}))
        patterns.append(
            ErrorPattern(
                message=key,
                count=count,
                services=services,
                first_seen=timestamps[0] if timestamps else None,
                last_seen=timestamps[-1] if timestamps else None,
                example=matches[0].message,
            )
        )

    return patterns
