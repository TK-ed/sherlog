import re
import sys
from collections.abc import Iterator

from sherlog.parsers.auto_detect import detect_format, get_parser, strip_docker_prefix
from sherlog.parsers.base import LogEvent

# Matches service name from Docker prefix e.g. "api-1" → "api"
_SVC_RE = re.compile(r'^\S+Z\s+(\S+)\s+\|')


def read_stdin(service: str = "stdin") -> Iterator[LogEvent]:
    lines = sys.stdin.readlines()

    # Strip Docker prefixes + extract per-line service names
    cleaned: list[str] = []
    service_map: dict[int, str] = {}

    for i, line in enumerate(lines):
        # Extract service name from prefix before stripping
        svc_match = _SVC_RE.match(line.strip())
        if svc_match:
            # Normalize: "api-1" → "api", "my-worker-2" → "my-worker"
            raw_svc = svc_match.group(1)
            service_map[i] = re.sub(r'-\d+$', '', raw_svc)

        cleaned.append(strip_docker_prefix(line))

    fmt = detect_format(cleaned)
    parser = get_parser(fmt)

    for i, line in enumerate(cleaned):
        svc = service_map.get(i, service)
        event = parser(line, service=svc)
        if event:
            yield event
