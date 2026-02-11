"""
Launch and manage Playwright Trace Viewer sessions.

Wraps the `npx playwright show-trace` command to open trace files
in the Trace Viewer web application.
"""

import logging
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TraceViewerOptions:
    """Options for launching the Trace Viewer.

    Args:
        host: Hostname for the viewer server.
        port: Port for the viewer server (0 for auto-assign).
        browser: Browser to open the viewer in.
        headless: Run in headless mode (for CI/testing).
    """
    host: str = "localhost"
    port: int = 0
    browser: str = "chromium"
    headless: bool = False


def launch_trace_viewer(
    trace_path: str,
    options: Optional[TraceViewerOptions] = None,
) -> subprocess.Popen:
    """Launch the Playwright Trace Viewer for a trace file.

    Opens the trace in a web-based viewer where you can step through
    actions, inspect DOM snapshots, view network requests, and see
    screenshots at each point in the test execution.

    Args:
        trace_path: Path to a trace zip file or directory containing traces.
        options: Viewer configuration options.

    Returns:
        The subprocess running the trace viewer.

    Raises:
        FileNotFoundError: If the trace file does not exist.
        RuntimeError: If npx playwright is not available.

    Example:
        >>> proc = launch_trace_viewer("test-results/example/trace.zip")
        >>> proc.wait()
    """
    if options is None:
        options = TraceViewerOptions()

    path = Path(trace_path)
    if not path.exists():
        raise FileNotFoundError(f"Trace file not found: {trace_path}")

    cmd = [
        "npx", "playwright", "show-trace",
        str(path),
    ]

    if options.port:
        cmd.extend(["--port", str(options.port)])
    if options.host != "localhost":
        cmd.extend(["--host", options.host])

    logger.info("Launching Trace Viewer: %s", " ".join(cmd))

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError:
        raise RuntimeError(
            "npx not found. Ensure Node.js and Playwright are installed."
        )

    logger.info("Trace Viewer started (PID: %d)", proc.pid)
    return proc


def open_trace_in_browser(trace_path: str) -> None:
    """Open a trace file in the default system browser.

    This is a convenience wrapper that runs `npx playwright show-trace`
    and waits for the user to close the viewer.

    Args:
        trace_path: Path to a trace zip file.

    Raises:
        FileNotFoundError: If the trace file does not exist.
    """
    path = Path(trace_path)
    if not path.exists():
        raise FileNotFoundError(f"Trace file not found: {trace_path}")

    logger.info("Opening trace in browser: %s", trace_path)
    result = subprocess.run(
        ["npx", "playwright", "show-trace", str(path)],
        check=False,
    )
    if result.returncode != 0:
        logger.error("Trace Viewer exited with code %d", result.returncode)
        sys.exit(result.returncode)
