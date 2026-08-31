"""
Detect cascading failures: service A starts erroring, then service B
starts erroring within a short window — suggesting A may have contributed to B.
"""

from sherlog.detect.config import DetectorConfig
from sherlog.detect.evidence import nearest_events
from sherlog.parsers.base import LogEvent

ERROR_LEVELS = {"ERROR", "CRITICAL", "FATAL"}


def _first_error_time(events: list[LogEvent], service: str):
    svc_events = [
        e
        for e in events
        if e.service == service and e.level in ERROR_LEVELS and e.timestamp is not None
    ]
    if not svc_events:
        return None
    return min(e.timestamp for e in svc_events)


def detect_cascades(
    events: list[LogEvent],
    services: list[str],
    config: DetectorConfig | None = None,
) -> list[dict]:
    """Detect services that begin erroring shortly after another service."""
    config = config or DetectorConfig()
    anomalies = []

    # get first error time per service
    first_errors = {}
    for svc in services:
        t = _first_error_time(events, svc)
        if t:
            count = sum(1 for e in events if e.service == svc and e.level in ERROR_LEVELS)
            if count >= config.min_errors:
                first_errors[svc] = {"timestamp": t, "count": count}

    # find pairs where B starts erroring shortly after A
    svcs_by_time = sorted(first_errors.items(), key=lambda x: x[1]["timestamp"])
    seen = set()

    for i, (svc_a, data_a) in enumerate(svcs_by_time):
        time_a = data_a["timestamp"]
        for svc_b, data_b in svcs_by_time[i + 1 :]:
            time_b = data_b["timestamp"]
            gap = (time_b - time_a).total_seconds()
            if 0 < gap <= config.cascade_window_seconds:
                key = (svc_a, svc_b)
                if key in seen:
                    continue

                seen.add(key)
                evidence = []
                evidence.extend(
                    nearest_events(
                        events,
                        time_a,
                        service=svc_a,
                        levels=ERROR_LEVELS,
                        limit=max(1, config.evidence_limit // 2),
                    )
                )
                evidence.extend(
                    nearest_events(
                        events,
                        time_b,
                        service=svc_b,
                        levels=ERROR_LEVELS,
                        limit=max(1, config.evidence_limit // 2),
                    )
                )

                anomalies.append(
                    {
                        "type": "cascade",
                        "timestamp": time_a,
                        "severity": "ERROR",
                        "title": f"Suspected cascading failure: {svc_a} → {svc_b}",
                        "detail": (
                            f"'{svc_b}' started erroring {gap:.0f}s after '{svc_a}' — "
                            "timing suggests a possible upstream dependency failure"
                        ),
                        "services": [svc_a, svc_b],
                        "confidence": "medium",
                        "metrics": {
                            "gap_seconds": gap,
                            "source_error_count": data_a["count"],
                            "affected_error_count": data_b["count"],
                            "cascade_window_seconds": config.cascade_window_seconds,
                        },
                        "evidence": evidence[: config.evidence_limit],
                    }
                )

    return anomalies
