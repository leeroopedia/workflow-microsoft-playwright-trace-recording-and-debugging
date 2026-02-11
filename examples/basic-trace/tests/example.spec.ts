import { test, expect } from '@playwright/test';

/**
 * Basic test demonstrating trace recording.
 *
 * When run with `trace: 'on'` in the config (or `--trace on` on the CLI),
 * Playwright records a trace zip file for each test. The trace contains:
 * - DOM snapshots at each action
 * - Screenshots at each action
 * - Network request/response data
 * - Console messages
 * - Test source code mapping
 *
 * After running, open the trace with:
 *   npx playwright show-trace test-results/<test-name>/trace.zip
 */
test.describe('Playwright homepage', () => {
  test('has title', async ({ page }) => {
    await page.goto('https://playwright.dev/');

    // The trace captures the page state at this assertion
    await expect(page).toHaveTitle(/Playwright/);
  });

  test('get started link navigates to intro page', async ({ page }) => {
    await page.goto('https://playwright.dev/');

    // Each click and navigation is recorded in the trace
    await page.getByRole('link', { name: 'Get started' }).click();

    // The trace shows the page state before and after navigation
    await expect(page.getByRole('heading', { name: 'Installation' })).toBeVisible();
  });
});
