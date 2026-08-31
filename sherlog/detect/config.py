"""Detector configuration and sensitivity presets for sherlog."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DetectorConfig:
    """Runtime tuning values used by anomaly detectors."""

    spike_threshold: float = 0.30
    spike_delta: float = 0.20
    baseline_buckets: int = 5
    min_events_per_bucket: int = 3
    cascade_window_seconds: int = 30
    min_errors: int = 3
    silence_threshold_seconds: int = 120
    evidence_limit: int = 5


SENSITIVITY_PRESETS: dict[str, DetectorConfig] = {
    "low": DetectorConfig(
        spike_threshold=0.50,
        spike_delta=0.30,
        cascade_window_seconds=20,
        min_errors=5,
        silence_threshold_seconds=300,
    ),
    "medium": DetectorConfig(),
    "high": DetectorConfig(
        spike_threshold=0.20,
        spike_delta=0.12,
        cascade_window_seconds=90,
        min_errors=2,
        silence_threshold_seconds=60,
    ),
}


def get_detector_config(sensitivity: str = "medium") -> DetectorConfig:
    """Return detector configuration for a named sensitivity preset."""
    try:
        return SENSITIVITY_PRESETS[sensitivity.lower()]
    except KeyError as exc:
        valid = ", ".join(sorted(SENSITIVITY_PRESETS))
        raise ValueError(f"Unknown sensitivity '{sensitivity}'. Expected one of: {valid}") from exc
