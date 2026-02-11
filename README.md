# Playwright Trace Recording and Debugging

> Record comprehensive execution traces during Playwright test runs and analyze them visually to debug failures.

## Overview

### What is this?

Playwright's trace system captures a complete record of everything that happens during a test: DOM snapshots, screenshots, network requests, console logs, and the exact sequence of actions. This repository demonstrates how to configure, capture, and analyze traces to quickly identify why tests fail.

### Why use this?

When a test fails in CI, you typically get only an error message and a stack trace. Figuring out *what the page actually looked like* at the moment of failure is the hard part. Traces solve this by giving you a full replay of the test execution, including the page state before and after every action. Without traces, debugging CI failures often means adding `console.log` statements, re-running tests repeatedly, or trying to reproduce issues locally.

### When to use this?

- Tests fail intermittently in CI and you cannot reproduce them locally
- You need to understand exactly what the page looked like at each step of a test
- Network requests return unexpected responses during test execution
- You want to compare the DOM state before and after a specific action
- You are debugging timing issues between test actions and page rendering

**Example use cases:**
- A login test fails on retry in CI -- open the trace to see the actual form state and network responses
- An element click hits the wrong target -- inspect the DOM snapshot to see overlapping elements
- A page loads slowly in CI -- check network timing in the trace to find the bottleneck

---

## Quick Start

### Prerequisites

- Node.js 18+
- Python 3.10+ (for the analysis scripts)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-microsoft-playwright-trace-recording-and-debugging.git
cd workflow-microsoft-playwright-trace-recording-and-debugging
npm install
pip install -r requirements.txt
npx playwright install chromium
```

### Basic Usage

```bash
# 1. Run the example tests with tracing enabled
npx playwright test --config examples/basic-trace/playwright.config.ts --trace on

# 2. Open the trace viewer for a test result
npx playwright show-trace test-results/*/trace.zip

# 3. Or analyze a trace programmatically
python scripts/analyze_trace.py test-results/*/trace.zip
```

---

## Project Structure

```
workflow-microsoft-playwright-trace-recording-and-debugging/
├── README.md
├── package.json
├── requirements.txt              # Python deps for analysis scripts
├── config/
│   └── trace_defaults.yaml       # Default trace configuration options
├── src/
│   ├── tracing/
│   │   ├── __init__.py
│   │   └── config_generator.py   # Generate playwright.config.ts with trace settings
│   ├── viewer/
│   │   ├── __init__.py
│   │   └── trace_server.py       # Launch and manage trace viewer sessions
│   └── analysis/
│       ├── __init__.py
│       ├── trace_parser.py       # Parse trace zip archives
│       ├── action_analyzer.py    # Analyze action sequences and failures
│       └── report_generator.py   # Generate summary reports from traces
├── scripts/
│   ├── run_with_tracing.py       # Run Playwright tests with trace collection
│   ├── analyze_trace.py          # Analyze a trace file and print summary
│   └── open_trace_viewer.py      # Launch the Trace Viewer for a trace file
├── tests/
│   └── test_trace_parser.py      # Tests for the trace parsing module
├── examples/
│   ├── basic-trace/
│   │   ├── playwright.config.ts  # Config with trace: 'on'
│   │   └── tests/
│   │       └── example.spec.ts   # Simple test that produces a trace
│   └── advanced-trace/
│       ├── playwright.config.ts  # Config with selective tracing
│       └── tests/
│           └── multi-step.spec.ts # Multi-step test with failure scenario
└── .gitignore
```

**Why this structure?**

This workflow spans test configuration (TypeScript/Playwright), trace analysis (Python), and developer tooling. The structure separates these concerns:
- `examples/` contains runnable Playwright test projects that produce traces
- `src/` contains Python modules for programmatic trace analysis
- `scripts/` provides CLI entry points for common operations
- `config/` holds default settings that scripts reference

---

## Configuration

### Trace Modes

Configure tracing in `playwright.config.ts` under the `use` section:

| Mode | Description | When to Use |
|------|-------------|-------------|
| `'off'` | No traces collected | Production test runs where speed matters |
| `'on'` | Record every test | Local debugging, always want full data |
| `'retain-on-failure'` | Keep traces only for failed tests | CI default for moderate overhead |
| `'on-first-retry'` | Record on first retry only | **Recommended CI default** |
| `'on-all-retries'` | Record on every retry | Investigating flaky tests |

### Trace Options (Object Form)

```typescript
// playwright.config.ts
export default defineConfig({
  use: {
    trace: {
      mode: 'on-first-retry',
      snapshots: true,      // DOM snapshots at each action
      screenshots: true,    // Visual screenshots at each action
      sources: true,        // Include test source code
      attachments: true,    // Include test attachments
    },
  },
});
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `trace` | Trace collection strategy | `'off'` |
| `trace.snapshots` | Capture DOM snapshots | `true` |
| `trace.screenshots` | Capture screenshots | `true` |
| `trace.sources` | Include source code in trace | `true` |
| `trace.attachments` | Include test attachments | `true` |
| `--trace` (CLI) | Override trace mode at runtime | Config value |

---

## Detailed Usage

### Step-by-Step Guide

#### Step 1: Configure Trace Collection

Set the trace strategy in your Playwright config:

```typescript
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  use: {
    trace: 'on-first-retry',  // Record traces on first retry
  },
  retries: 1,  // Enable retries so on-first-retry can trigger
});
```

#### Step 2: Run Tests with Tracing

```bash
# Use the configured strategy
npx playwright test

# Override to always record traces
npx playwright test --trace on

# Record traces only for failures
npx playwright test --trace retain-on-failure
```

#### Step 3: Capture Trace Data Programmatically

For fine-grained control, use the `context.tracing` API directly:

```typescript
const context = await browser.newContext();

// Start tracing with specific options
await context.tracing.start({
  name: 'my-trace',
  screenshots: true,
  snapshots: true,
});

const page = await context.newPage();
await page.goto('https://example.com');
await page.getByRole('button', { name: 'Submit' }).click();

// Stop and save the trace
await context.tracing.stop({ path: 'traces/my-trace.zip' });
```

#### Step 4: Open the Trace Viewer

```bash
# Open a specific trace file
npx playwright show-trace traces/my-trace.zip

# Open from the HTML report (click on any failed test)
npx playwright show-report
```

#### Step 5: Analyze Traces Programmatically

```bash
# Print a summary of actions, errors, and timing
python scripts/analyze_trace.py traces/my-trace.zip

# Generate a detailed report
python scripts/analyze_trace.py traces/my-trace.zip --output report.json
```

### Advanced Options

**CLI flag override:**
```bash
npx playwright test --trace on          # Force all traces
npx playwright test --trace off         # Disable all traces
```

**Programmatic chunk recording:**
```typescript
await context.tracing.start({ name: 'login-flow', snapshots: true });

// Chunk 1: Login
await context.tracing.startChunk({ title: 'Login Step' });
await page.goto('/login');
await page.fill('#email', 'user@example.com');
await context.tracing.stopChunk({ path: 'traces/login.zip' });

// Chunk 2: Dashboard
await context.tracing.startChunk({ title: 'Dashboard Step' });
await page.goto('/dashboard');
await context.tracing.stopChunk({ path: 'traces/dashboard.zip' });

await context.tracing.stop();
```

**Environment variable for CI:**
```bash
PLAYWRIGHT_TRACE=on npx playwright test
```

---

## Development

### Running Tests

```bash
# Run the Python analysis tests
pytest tests/

# Run the example Playwright tests
npx playwright test --config examples/basic-trace/playwright.config.ts
```

### Code Style

- Python: follows PEP 8, type hints on all functions
- TypeScript: follows Playwright project conventions

---

## References

- [Playwright Trace Viewer Documentation](https://playwright.dev/docs/trace-viewer)
- [Playwright Test Configuration](https://playwright.dev/docs/test-configuration)
- [Playwright GitHub Repository](https://github.com/microsoft/playwright)
- [Trace Viewer Intro Guide](https://playwright.dev/docs/trace-viewer-intro)

---

## License

MIT
