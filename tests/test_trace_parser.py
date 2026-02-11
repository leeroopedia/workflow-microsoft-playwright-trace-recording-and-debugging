"""
Tests for the trace parsing module.

These tests verify that trace zip archives are correctly parsed into
structured Python objects. They use synthetic trace data to avoid
depending on actual Playwright test runs.
"""

import json
import os
import tempfile
import zipfile
from pathlib import Path

import pytest

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis.trace_parser import parse_trace, TraceArchive
from src.analysis.action_analyzer import analyze_actions
from src.analysis.report_generator import generate_report, ReportFormat


def _create_test_trace(tmp_path: Path) -> Path:
    """Create a minimal synthetic trace zip file for testing."""
    trace_path = tmp_path / "test-trace.zip"

    trace_events = [
        json.dumps({
            "type": "context-options",
            "browserName": "chromium",
            "platform": "linux",
            "sdkVersion": "1.50.0",
            "traceVersion": 8,
        }),
        json.dumps({
            "type": "action",
            "apiName": "page.goto",
            "params": {"url": "https://example.com"},
            "startTime": 1000,
            "endTime": 1500,
            "pageUrl": "about:blank",
        }),
        json.dumps({
            "type": "action",
            "apiName": "locator.click",
            "params": {"selector": "text=Submit"},
            "startTime": 1600,
            "endTime": 1650,
            "pageUrl": "https://example.com",
        }),
        json.dumps({
            "type": "action",
            "apiName": "expect.toBeVisible",
            "params": {},
            "startTime": 1700,
            "endTime": 2200,
            "pageUrl": "https://example.com",
            "error": {"message": "Timeout waiting for element"},
        }),
    ]

    network_events = [
        json.dumps({
            "type": "resource-snapshot",
            "snapshot": {
                "request": {"url": "https://example.com", "method": "GET"},
                "response": {
                    "status": 200,
                    "content": {"size": 1024},
                },
                "_resourceType": "document",
                "startedDateTime": 1000,
                "time": 250,
            },
        }),
        json.dumps({
            "type": "resource-snapshot",
            "snapshot": {
                "request": {"url": "https://example.com/api/data", "method": "GET"},
                "response": {
                    "status": 404,
                    "content": {"size": 0},
                },
                "_resourceType": "fetch",
                "startedDateTime": 1100,
                "time": 50,
            },
        }),
    ]

    with zipfile.ZipFile(trace_path, "w") as zf:
        zf.writestr("trace.trace", "\n".join(trace_events))
        zf.writestr("trace.network", "\n".join(network_events))

    return trace_path


class TestTraceParser:
    """Tests for parse_trace function."""

    def test_parse_valid_trace(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))

        assert isinstance(archive, TraceArchive)
        assert archive.browser_name == "chromium"
        assert archive.platform == "linux"
        assert archive.playwright_version == "1.50.0"
        assert archive.trace_version == 8

    def test_parse_events(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))

        # 4 trace events: context-options + 3 actions
        assert len(archive.events) == 4

    def test_parse_network_entries(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))

        assert len(archive.network_entries) == 2
        assert archive.network_entries[0].url == "https://example.com"
        assert archive.network_entries[0].status == 200
        assert archive.network_entries[1].status == 404

    def test_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            parse_trace("/nonexistent/trace.zip")


class TestActionAnalyzer:
    """Tests for analyze_actions function."""

    def test_action_count(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        assert summary.total_actions == 3

    def test_failed_action_detection(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        assert summary.failed_actions == 1
        assert summary.first_failure is not None
        assert summary.first_failure.api_name == "expect.toBeVisible"

    def test_slowest_action(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        assert summary.slowest_action is not None
        assert summary.slowest_action.api_name in ("page.goto", "expect.toBeVisible")

    def test_duration_calculation(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        # page.goto: 500ms + locator.click: 50ms + expect.toBeVisible: 500ms
        assert summary.total_duration_ms == 1050.0


class TestReportGenerator:
    """Tests for generate_report function."""

    def test_text_report(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        report = generate_report(archive, summary, ReportFormat.TEXT)

        assert "Trace Analysis Report" in report
        assert "chromium" in report
        assert "page.goto" in report
        assert "FAIL" in report

    def test_json_report(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        report = generate_report(archive, summary, ReportFormat.JSON)
        data = json.loads(report)

        assert data["metadata"]["browser"] == "chromium"
        assert data["summary"]["total_actions"] == 3
        assert data["summary"]["failed_actions"] == 1
        assert len(data["network"]["failed"]) == 1

    def test_json_report_has_first_failure(self, tmp_path: Path) -> None:
        trace_path = _create_test_trace(tmp_path)
        archive = parse_trace(str(trace_path))
        summary = analyze_actions(archive)

        report = generate_report(archive, summary, ReportFormat.JSON)
        data = json.loads(report)

        assert "first_failure" in data
        assert data["first_failure"]["api_name"] == "expect.toBeVisible"
