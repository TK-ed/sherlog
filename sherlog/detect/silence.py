"""Detect when a service suddenly stops emitting logs."""

from sherlog.detect.config import DetectorConfig
from sherlog.detect.evidence import format_event_evidence
from sherlog.parsers.base import LogEvent


def detect_silences(
    events: list[LogEvent],
    services: list[str],
    config: DetectorConfig | None = None,
) -> list[dict]:
    """Detect unusually long gaps between log events for each service."""
    config = config or DetectorConfig()
    anomalies = []

    for service in services:
        svc_events = sorted(
            [e for e in events if e.service == service and e.timestamp is not None],
            key=lambda e: e.timestamp,
        )
        if len(svc_events) < 2:
            continue

        for i in range(1, len(svc_events)):
            gap = svc_events[i].timestamp - svc_events[i - 1].timestamp
            gap_seconds = gap.total_seconds()
            if gap_seconds > config.silence_threshold_seconds:
                anomalies.append(
                    {
                        "type": "silence",
                        "timestamp": svc_events[i - 1].timestamp,
                        "severity": "WARNING",
                        "title": f"Service silence: {service}",
                        "detail": (
                            f"No logs from '{service}' for "
                            f"{int(gap_seconds)}s "
                            f"({svc_events[i - 1].timestamp.strftime('%H:%M:%S')} → "
                            f"{svc_events[i].timestamp.strftime('%H:%M:%S')})"
                        ),
                        "services": [service],
                        "confidence": "medium",
                        "metrics": {
                            "gap_seconds": gap_seconds,
                            "silence_threshold_seconds": config.silence_threshold_seconds,
                        },
                        "evidence": [
                            format_event_evidence(svc_events[i - 1]),
                            format_event_evidence(svc_events[i]),
                        ],
                    }
                )

    return anomalies
