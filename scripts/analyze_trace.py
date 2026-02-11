#!/usr/bin/env python3
"""
Analyze a Playwright trace file and print a summary report.

Parses the trace zip archive, extracts action events and network data,
and produces a report showing the action timeline, failures, and
network activity.

Usage:
    python scripts/analyze_trace.py <trace-file>
    python scripts/analyze_trace.py <trace-file> --format json
    python scripts/analyze_trace.py <trace-file> --output report.json
    python scripts/analyze_trace.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis.trace_parser import parse_trace
from src.analysis.action_analyzer import analyze_actions
from src.analysis.report_generator import generate_report, ReportFormat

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
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--output", "-o",
        help="Write report to a file instead of stdout",
    )
    args = parser.parse_args()

    trace_path = Path(args.trace_file)
    if not trace_path.exists():
        logger.error("Trace file not found: %s", trace_path)
        sys.exit(1)

    logger.info("Parsing trace: %s", trace_path)
    archive = parse_trace(str(trace_path))

    logger.info("Analyzing actions...")
    summary = analyze_actions(archive)

    fmt = ReportFormat.JSON if args.format == "json" else ReportFormat.TEXT
    report = generate_report(archive, summary, fmt)

    if args.output:
        output_path = Path(args.output)
        output_path.write_text(report)
        logger.info("Report written to %s", output_path)
    else:
        print(report)


if __name__ == "__main__":
    main()
