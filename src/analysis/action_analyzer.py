"""
Analyze action sequences from parsed trace data.

Extracts action events from a trace, identifies failures, computes
timing statistics, and produces a structured summary.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

from .trace_parser import TraceArchive, TraceEvent

logger = logging.getLogger(__name__)


@dataclass
class ActionInfo:
    """Details of a single recorded action.

    Args:
        api_name: The Playwright API call (e.g., 'page.click', 'locator.fill').
        params: Parameters passed to the API call.
        start_time: Monotonic start timestamp.
        end_time: Monotonic end timestamp.
        duration_ms: Action duration in milliseconds.
        error: Error message if the action failed.
        page_url: URL of the page when the action occurred.
    """
    api_name: str
    params: dict[str, Any]
    start_time: float
    end_time: float
    duration_ms: float
    error: Optional[str] = None
    page_url: str = ""


@dataclass
class ActionSummary:
    """Summary of all actions in a trace.

    Args:
        actions: Ordered list of recorded actions.
        total_actions: Total number of actions.
        failed_actions: Number of actions that failed.
        total_duration_ms: Sum of all action durations.
        slowest_action: The action with the longest duration.
        first_failure: The first action that failed, if any.
    """
    actions: list[ActionInfo] = field(default_factory=list)
    total_actions: int = 0
    failed_actions: int = 0
    total_duration_ms: float = 0.0
    slowest_action: Optional[ActionInfo] = None
    first_failure: Optional[ActionInfo] = None


def analyze_actions(archive: TraceArchive) -> ActionSummary:
    """Analyze the action sequence from a parsed trace.

    Extracts all action events, computes timing statistics, and
    identifies failures.

    Args:
        archive: A parsed trace archive from trace_parser.parse_trace().

    Returns:
        An ActionSummary with statistics and details about every action.

    Example:
        >>> archive = parse_trace("trace.zip")
        >>> summary = analyze_actions(archive)
        >>> print(f"{summary.total_actions} actions, {summary.failed_actions} failed")
        12 actions, 1 failed
    """
    summary = ActionSummary()

    for event in archive.events:
        if event.type not in ("before", "after", "action"):
            continue

        action = _extract_action(event)
        if action is None:
            continue

        summary.actions.append(action)
        summary.total_actions += 1
        summary.total_duration_ms += action.duration_ms

        if action.error:
            summary.failed_actions += 1
            if summary.first_failure is None:
                summary.first_failure = action

        if (
            summary.slowest_action is None
            or action.duration_ms > summary.slowest_action.duration_ms
        ):
            summary.slowest_action = action

    logger.info(
        "Analyzed %d actions: %d failed, %.1fms total",
        summary.total_actions, summary.failed_actions, summary.total_duration_ms,
    )
    return summary


def _extract_action(event: TraceEvent) -> Optional[ActionInfo]:
    """Extract an ActionInfo from a trace event."""
    data = event.data

    api_name = data.get("apiName", data.get("method", ""))
    if not api_name:
        return None

    params = data.get("params", {})
    start_time = data.get("startTime", 0)
    end_time = data.get("endTime", start_time)
    duration_ms = end_time - start_time

    error = None
    error_data = data.get("error", {})
    if error_data:
        if isinstance(error_data, dict):
            error = error_data.get("message", str(error_data))
        else:
            error = str(error_data)

    page_url = data.get("pageUrl", params.get("url", ""))

    return ActionInfo(
        api_name=api_name,
        params=params,
        start_time=start_time,
        end_time=end_time,
        duration_ms=duration_ms,
        error=error,
        page_url=page_url,
    )
