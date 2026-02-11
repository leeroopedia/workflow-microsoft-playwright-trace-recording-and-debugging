#!/usr/bin/env python3
"""
Run Playwright tests with trace collection enabled.

Wraps `npx playwright test` with the --trace flag and optionally
generates a config file with the desired trace settings.

Usage:
    python scripts/run_with_tracing.py
    python scripts/run_with_tracing.py --trace on
    python scripts/run_with_tracing.py --trace retain-on-failure --config examples/basic-trace/playwright.config.ts
    python scripts/run_with_tracing.py --help
"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

TRACE_MODES = [
    "off", "on", "retain-on-failure",
    "on-first-retry", "on-all-retries", "retain-on-first-failure",
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--trace",
        choices=TRACE_MODES,
        default="on",
        help="Trace collection mode (default: on)",
    )
    parser.add_argument(
        "--config", "-c",
        default="examples/basic-trace/playwright.config.ts",
        help="Path to playwright.config.ts (default: examples/basic-trace/playwright.config.ts)",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run tests in headed mode",
    )
    parser.add_argument(
        "--project",
        help="Run tests for a specific project only",
    )
    parser.add_argument(
        "test_filter",
        nargs="*",
        help="Optional test filter patterns",
    )
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        logger.error("Config file not found: %s", config_path)
        sys.exit(1)

    cmd = [
        "npx", "playwright", "test",
        "--config", str(config_path),
        f"--trace={args.trace}",
    ]

    if args.headed:
        cmd.append("--headed")
    if args.project:
        cmd.extend(["--project", args.project])
    cmd.extend(args.test_filter)

    logger.info("Running: %s", " ".join(cmd))

    result = subprocess.run(cmd, check=False)

    if result.returncode == 0:
        logger.info("All tests passed.")
    else:
        logger.warning(
            "Tests exited with code %d. Check test-results/ for traces.",
            result.returncode,
        )

    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
