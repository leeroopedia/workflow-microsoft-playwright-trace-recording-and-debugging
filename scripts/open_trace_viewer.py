#!/usr/bin/env python3
"""
Launch the Playwright Trace Viewer for a trace file.

Opens the trace in a web-based viewer for visual inspection of
actions, DOM snapshots, network requests, and screenshots.

Usage:
    python scripts/open_trace_viewer.py <trace-file>
    python scripts/open_trace_viewer.py test-results/example/trace.zip
    python scripts/open_trace_viewer.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.viewer.trace_server import open_trace_in_browser

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "trace_file",
        help="Path to a Playwright trace .zip file",
    )
    args = parser.parse_args()

    trace_path = Path(args.trace_file)
    if not trace_path.exists():
        logger.error("Trace file not found: %s", trace_path)
        sys.exit(1)

    logger.info("Opening Trace Viewer for: %s", trace_path)
    open_trace_in_browser(str(trace_path))


if __name__ == "__main__":
    main()
