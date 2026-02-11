"""
Parse Playwright trace zip archives.

Trace archives contain:
- *.trace files: JSON-lines with action events, resource references, and metadata
- *.network files: JSON-lines with HAR-style network entries
- *.stacks files: Call stack data for source mapping
- resources/: Directory of SHA1-named resource blobs (images, etc.)

This module extracts and parses the event data into Python objects.
"""

import json
import logging
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class TraceEvent:
    """A single event from a trace file.

    Args:
        type: Event type (e.g., 'context-options', 'action', 'event', 'resource-snapshot').
        timestamp: Monotonic timestamp in milliseconds.
        data: Full event payload.
    """
    type: str
    timestamp: float
    data: dict[str, Any]


@dataclass
class NetworkEntry:
    """A network request/response pair from a trace.

    Args:
        url: Request URL.
        method: HTTP method.
        status: Response status code.
        resource_type: Resource type (document, script, fetch, etc.).
        start_time: Request start timestamp.
        duration_ms: Total request duration in milliseconds.
        response_size: Response body size in bytes.
    """
    url: str
    method: str
    status: int
    resource_type: str
    start_time: float
    duration_ms: float
    response_size: int


@dataclass
class TraceArchive:
    """Parsed content of a Playwright trace zip archive.

    Args:
        path: Path to the source trace file.
        events: Parsed trace events.
        network_entries: Parsed network request/response entries.
        context_options: Browser context configuration from the trace.
        trace_version: Trace format version number.
        browser_name: Browser used during the trace.
        platform: OS platform.
        playwright_version: Playwright version string.
    """
    path: str
    events: list[TraceEvent] = field(default_factory=list)
    network_entries: list[NetworkEntry] = field(default_factory=list)
    context_options: dict[str, Any] = field(default_factory=dict)
    trace_version: Optional[int] = None
    browser_name: str = ""
    platform: str = ""
    playwright_version: str = ""


def parse_trace(trace_path: str) -> TraceArchive:
    """Parse a Playwright trace zip archive.

    Reads the trace zip file and extracts all event data, network entries,
    and metadata into a structured TraceArchive object.

    Args:
        trace_path: Path to the trace .zip file.

    Returns:
        A TraceArchive containing all parsed trace data.

    Raises:
        FileNotFoundError: If the trace file does not exist.
        zipfile.BadZipFile: If the file is not a valid zip archive.

    Example:
        >>> archive = parse_trace("test-results/example/trace.zip")
        >>> print(f"Found {len(archive.events)} events")
        Found 42 events
    """
    path = Path(trace_path)
    if not path.exists():
        raise FileNotFoundError(f"Trace file not found: {trace_path}")

    archive = TraceArchive(path=trace_path)

    with zipfile.ZipFile(path, "r") as zf:
        for name in zf.namelist():
            if name.endswith(".trace"):
                _parse_trace_file(zf, name, archive)
            elif name.endswith(".network"):
                _parse_network_file(zf, name, archive)

    logger.info(
        "Parsed trace: %d events, %d network entries from %s",
        len(archive.events), len(archive.network_entries), trace_path,
    )
    return archive


def _parse_trace_file(
    zf: zipfile.ZipFile, name: str, archive: TraceArchive
) -> None:
    """Parse a .trace JSON-lines file within the zip archive."""
    with zf.open(name) as f:
        for line_bytes in f:
            line = line_bytes.decode("utf-8").strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("Skipping malformed trace line in %s", name)
                continue

            event_type = entry.get("type", "")

            if event_type == "context-options":
                archive.context_options = entry
                archive.browser_name = entry.get("browserName", "")
                archive.platform = entry.get("platform", "")
                archive.playwright_version = entry.get("sdkVersion", "")
                if "traceVersion" in entry:
                    archive.trace_version = entry["traceVersion"]

            timestamp = entry.get("startTime", entry.get("timestamp", 0))
            archive.events.append(TraceEvent(
                type=event_type,
                timestamp=timestamp,
                data=entry,
            ))


def _parse_network_file(
    zf: zipfile.ZipFile, name: str, archive: TraceArchive
) -> None:
    """Parse a .network JSON-lines file within the zip archive."""
    with zf.open(name) as f:
        for line_bytes in f:
            line = line_bytes.decode("utf-8").strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("Skipping malformed network line in %s", name)
                continue

            if entry.get("type") != "resource-snapshot":
                continue

            snapshot = entry.get("snapshot", {})
            request = snapshot.get("request", {})
            response = snapshot.get("response", {})

            archive.network_entries.append(NetworkEntry(
                url=request.get("url", ""),
                method=request.get("method", "GET"),
                status=response.get("status", 0),
                resource_type=snapshot.get("_resourceType", "other"),
                start_time=snapshot.get("startedDateTime", 0),
                duration_ms=snapshot.get("time", 0),
                response_size=response.get("content", {}).get("size", 0),
            ))
