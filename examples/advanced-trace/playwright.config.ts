import { defineConfig, devices } from '@playwright/test';

/**
 * Advanced Playwright configuration demonstrating selective tracing.
 *
 * Uses `trace: 'retain-on-failure'` to minimize overhead while still
 * capturing traces for failed tests. Also demonstrates the object form
 * of the trace option for fine-grained control.
 *
 * @see https://playwright.dev/docs/trace-viewer
 */
export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 2,
  workers: process.env.CI ? 1 : undefined,
  reporter: [['html', { open: 'never' }]],
  timeout: 30000,

  use: {
    /* Use object form for fine-grained trace control */
    trace: {
      mode: 'retain-on-failure',
      snapshots: true,
      screenshots: true,
      sources: true,
    },
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
