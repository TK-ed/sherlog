"""
Auto-detect the log format of a file/stream and return the right parser.
Strategy: sample first 20 non-empty lines and score each parser.
"""

import json
import re
from collections.abc import Callable

LOGFMT_RE = re.compile(r"\w+=\S+")

# Matches Docker Compose prefix:
# "2026-08-04T14:03:05.123456789Z service-1  | actual log line"
DOCKER_PREFIX_RE = re.compile(r"^\S+Z\s+\S+\s+\|\s+")


def strip_docker_prefix(line: str) -> str:
    """Strip Docker Compose timestamp prefix from a line."""
    match = DOCKER_PREFIX_RE.match(line)
    if match:
        return line[match.end() :]
    return line


def detect_format(lines: list[str]) -> str:
    """Returns 'json', 'logfmt', or 'plaintext'."""

    # ✅ Strip Docker prefix BEFORE scoring
    sample = [strip_docker_prefix(line.strip()) for line in lines if line.strip()][:20]

    json_score = logfmt_score = 0

    for line in sample:
        if line.startswith("{"):
            try:
                json.loads(line)
                json_score += 2
                continue
            except json.JSONDecodeError:
                pass
        if len(LOGFMT_RE.findall(line)) >= 3:
            logfmt_score += 1

    if json_score >= logfmt_score and json_score > 0:
        return "json"
    if logfmt_score > json_score:
        return "logfmt"
    return "plaintext"


def get_parser(fmt: str) -> Callable:
    if fmt == "json":
        from sherlog.parsers import json_parser

        return json_parser.parse_line
    if fmt == "logfmt":
        from sherlog.parsers import logfmt_parser

        return logfmt_parser.parse_line
    from sherlog.parsers import plaintext_parser

    return plaintext_parser.parse_line
