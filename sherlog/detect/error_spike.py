"""Detect sudden spikes in error rate across time buckets."""

from datetime import datetime, timedelta

from sherlog.detect.config import DetectorConfig
from sherlog.detect.evidence import events_between
from sherlog.parsers.base import LogEvent

ERROR_LEVELS = {"ERROR", "CRITICAL", "FATAL"}


def detect_error_spikes(
    rates: dict[datetime, float],
    events: list[LogEvent] | None = None,
    bucket_seconds: int = 60,
    config: DetectorConfig | None = None,
) -> list[dict]:
    """
    Detect buckets where the error rate crosses the configured threshold.

    rates: output of window.error_rate_per_bucket()
    events: optional raw events used to attach evidence snippets
    bucket_seconds: size of each rate bucket
    config: optional detector tuning values
    """
    config = config or DetectorConfig()
    events = events or []
    anomalies = []
    timestamps = sorted(rates.keys())

    for i, ts in enumerate(timestamps):
        rate = rates[ts]
        if rate < config.spike_threshold:
            continue

        # compute baseline from previous buckets
        baseline_window = timestamps[max(0, i - config.baseline_buckets) : i]
        if not baseline_window:
            baseline = 0.0
        else:
            baseline = sum(rates[t] for t in baseline_window) / len(baseline_window)

        # spike = rate is significantly above baseline
        if rate > baseline + config.spike_delta:
            evidence = events_between(
                events,
                ts,
                ts + timedelta(seconds=bucket_seconds),
                levels=ERROR_LEVELS,
                limit=config.evidence_limit,
            )
            anomalies.append(
                {
                    "type": "error_spike",
                    "timestamp": ts,
                    "severity": "CRITICAL" if rate > 0.8 else "ERROR",
                    "title": "Error spike detected",
                    "detail": (
                        f"Error rate jumped to {rate * 100:.1f}% "
                        f"(baseline: {baseline * 100:.1f}%)"
                    ),
                    "confidence": "high" if rate > 0.8 and baseline < 0.2 else "medium",
                    "metrics": {
                        "current_error_rate": rate,
                        "baseline_error_rate": baseline,
                        "spike_threshold": config.spike_threshold,
                        "bucket_seconds": bucket_seconds,
                    },
                    "evidence": evidence,
                }
            )

    return anomalies
