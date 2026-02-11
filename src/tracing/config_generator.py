"""
Generate Playwright configuration files with trace settings.

Produces a playwright.config.ts file with the specified trace mode
and options, ready to use in a Playwright test project.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional

logger = logging.getLogger(__name__)

TraceMode = Literal[
    "off", "on", "retain-on-failure",
    "on-first-retry", "on-all-retries", "retain-on-first-failure"
]


@dataclass
class TraceConfig:
    """Configuration for Playwright trace collection.

    Args:
        mode: When to collect traces.
        snapshots: Whether to capture DOM snapshots at each action.
        screenshots: Whether to capture screenshots at each action.
        sources: Whether to include test source code in the trace.
        attachments: Whether to include test attachments.
        retries: Number of test retries (relevant for retry-based modes).
        timeout: Default test timeout in milliseconds.
        browser: Browser to run tests against.
        output_dir: Directory for test results and traces.
    """
    mode: TraceMode = "on-first-retry"
    snapshots: bool = True
    screenshots: bool = True
    sources: bool = True
    attachments: bool = True
    retries: int = 1
    timeout: int = 30000
    browser: str = "chromium"
    output_dir: str = "test-results"
    projects: list[str] = field(default_factory=lambda: ["chromium"])


def generate_playwright_config(
    config: TraceConfig,
    output_path: Optional[Path] = None,
) -> str:
    """Generate a playwright.config.ts file content with trace settings.

    Args:
        config: Trace configuration to apply.
        output_path: If provided, write the config to this file path.

    Returns:
        The generated TypeScript configuration as a string.

    Example:
        >>> cfg = TraceConfig(mode="on", snapshots=True)
        >>> content = generate_playwright_config(cfg)
        >>> print(content[:30])
        import { defineConfig, device
    """
    trace_value = _build_trace_value(config)
    projects = _build_projects(config.projects)

    content = f"""import {{ defineConfig, devices }} from '@playwright/test';

export default defineConfig({{
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: {config.retries},
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  timeout: {config.timeout},
  outputDir: '{config.output_dir}',

  use: {{
    trace: {trace_value},
  }},

  projects: [
{projects}
  ],
}});
"""

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content)
        logger.info("Wrote Playwright config to %s", output_path)

    return content


def _build_trace_value(config: TraceConfig) -> str:
    """Build the TypeScript trace configuration value.

    If all sub-options match defaults (all true), use the simple string form.
    Otherwise, use the object form with explicit options.
    """
    all_defaults = (
        config.snapshots and config.screenshots
        and config.sources and config.attachments
    )

    if all_defaults:
        return f"'{config.mode}'"

    parts = [f"mode: '{config.mode}'"]
    if not config.snapshots:
        parts.append("snapshots: false")
    if not config.screenshots:
        parts.append("screenshots: false")
    if not config.sources:
        parts.append("sources: false")
    if not config.attachments:
        parts.append("attachments: false")

    return "{ " + ", ".join(parts) + " }"


def _build_projects(browsers: list[str]) -> str:
    """Build the TypeScript projects array entries."""
    device_map = {
        "chromium": "Desktop Chrome",
        "firefox": "Desktop Firefox",
        "webkit": "Desktop Safari",
    }
    lines = []
    for browser in browsers:
        device_name = device_map.get(browser, "Desktop Chrome")
        lines.append(
            f"    {{ name: '{browser}', use: {{ ...devices['{device_name}'] }} }},"
        )
    return "\n".join(lines)
