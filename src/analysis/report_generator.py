"""
Generate summary reports from trace analysis results.

Produces human-readable text reports or structured JSON output
summarizing the trace contents, action timeline, failures, and
network activity.
"""

import json
import logging
from enum import Enum
from typing import Any

from .action_analyzer import ActionSummary
from .trace_parser import TraceArchive

logger = logging.getLogger(__name__)


class ReportFormat(Enum):
    """Output format for trace reports."""
    TEXT = "text"
    JSON = "json"


def generate_report(
    archive: TraceArchive,
    summary: ActionSummary,
    fmt: ReportFormat = ReportFormat.TEXT,
) -> str:
    """Generate a report from trace analysis results.

    Args:
        archive: The parsed trace archive.
        summary: Action analysis summary.
        fmt: Output format (text or json).

    Returns:
        The formatted report as a string.

    Example:
        >>> archive = parse_trace("trace.zip")
        >>> summary = analyze_actions(archive)
        >>> print(generate_report(archive, summary))
        === Trace Analysis Report ===
        ...
    """
    if fmt == ReportFormat.JSON:
        return _generate_json_report(archive, summary)
    return _generate_text_report(archive, summary)


def _generate_text_report(archive: TraceArchive, summary: ActionSummary) -> str:
    """Generate a human-readable text report."""
    lines: list[str] = []
    lines.append("=" * 50)
    lines.append("  Trace Analysis Report")
    lines.append("=" * 50)
    lines.append("")

    # Metadata
    lines.append("--- Metadata ---")
    lines.append(f"  Trace file:         {archive.path}")
    lines.append(f"  Browser:            {archive.browser_name or 'unknown'}")
    lines.append(f"  Platform:           {archive.platform or 'unknown'}")
    lines.append(f"  Playwright version: {archive.playwright_version or 'unknown'}")
    lines.append(f"  Trace format:       v{archive.trace_version or '?'}")
    lines.append("")

    # Action summary
    lines.append("--- Actions ---")
    lines.append(f"  Total actions:   {summary.total_actions}")
    lines.append(f"  Failed actions:  {summary.failed_actions}")
    lines.append(f"  Total duration:  {summary.total_duration_ms:.1f}ms")
    if summary.slowest_action:
        lines.append(
            f"  Slowest action:  {summary.slowest_action.api_name} "
            f"({summary.slowest_action.duration_ms:.1f}ms)"
        )
    lines.append("")

    # Action timeline
    if summary.actions:
        lines.append("--- Action Timeline ---")
        for i, action in enumerate(summary.actions, 1):
            status = "FAIL" if action.error else "OK"
            lines.append(
                f"  {i:3d}. [{status:4s}] {action.api_name:<40s} "
                f"{action.duration_ms:8.1f}ms"
            )
            if action.error:
                error_preview = action.error[:80]
                lines.append(f"         Error: {error_preview}")
        lines.append("")

    # Failure details
    if summary.first_failure:
        lines.append("--- First Failure ---")
        f = summary.first_failure
        lines.append(f"  API:    {f.api_name}")
        lines.append(f"  URL:    {f.page_url}")
        lines.append(f"  Error:  {f.error}")
        lines.append(f"  Params: {json.dumps(f.params, indent=2, default=str)}")
        lines.append("")

    # Network summary
    if archive.network_entries:
        lines.append("--- Network ---")
        lines.append(f"  Total requests: {len(archive.network_entries)}")

        failed = [e for e in archive.network_entries if e.status >= 400]
        if failed:
            lines.append(f"  Failed requests: {len(failed)}")
            for entry in failed[:5]:
                lines.append(
                    f"    {entry.status} {entry.method} {entry.url[:80]}"
                )
            if len(failed) > 5:
                lines.append(f"    ... and {len(failed) - 5} more")
        lines.append("")

    lines.append("=" * 50)
    return "\n".join(lines)


def _generate_json_report(archive: TraceArchive, summary: ActionSummary) -> str:
    """Generate a structured JSON report."""
    report: dict[str, Any] = {
        "metadata": {
            "trace_file": archive.path,
            "browser": archive.browser_name,
            "platform": archive.platform,
            "playwright_version": archive.playwright_version,
            "trace_version": archive.trace_version,
        },
        "summary": {
            "total_actions": summary.total_actions,
            "failed_actions": summary.failed_actions,
            "total_duration_ms": round(summary.total_duration_ms, 1),
            "total_network_requests": len(archive.network_entries),
        },
        "actions": [
            {
                "api_name": a.api_name,
                "duration_ms": round(a.duration_ms, 1),
                "error": a.error,
                "page_url": a.page_url,
            }
            for a in summary.actions
        ],
        "network": {
            "total": len(archive.network_entries),
            "failed": [
                {
                    "url": e.url,
                    "method": e.method,
                    "status": e.status,
                }
                for e in archive.network_entries
                if e.status >= 400
            ],
        },
    }

    if summary.first_failure:
        report["first_failure"] = {
            "api_name": summary.first_failure.api_name,
            "error": summary.first_failure.error,
            "page_url": summary.first_failure.page_url,
            "duration_ms": round(summary.first_failure.duration_ms, 1),
        }

    return json.dumps(report, indent=2, default=str)
