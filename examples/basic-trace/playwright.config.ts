import { defineConfig, devices } from '@playwright/test';

/**
 * Basic Playwright configuration with trace recording enabled.
 *
 * This config uses `trace: 'on'` to always record traces, which is
 * useful during development and local debugging. For CI, consider
 * using `trace: 'on-first-retry'` to reduce overhead.
 *
 * @see https://playwright.dev/docs/trace-viewer
 */
export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  timeout: 30000,

  use: {
    /* Always record traces for this example project */
    trace: 'on',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
