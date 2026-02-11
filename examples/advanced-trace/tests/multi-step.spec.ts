import { test, expect } from '@playwright/test';

/**
 * Multi-step test demonstrating advanced trace analysis scenarios.
 *
 * This test performs several sequential actions that produce a rich
 * trace file. When a step fails, the trace shows the exact page state
 * at the point of failure, including the DOM snapshot, screenshot,
 * and network activity.
 *
 * Run with: npx playwright test --config examples/advanced-trace/playwright.config.ts --trace on
 */
test.describe('Playwright documentation navigation', () => {
  test('navigate through documentation sections', async ({ page }) => {
    // Step 1: Navigate to the Playwright docs homepage
    await page.goto('https://playwright.dev/');
    await expect(page).toHaveTitle(/Playwright/);

    // Step 2: Click "Get started" and verify navigation
    await page.getByRole('link', { name: 'Get started' }).click();
    await expect(page.getByRole('heading', { name: 'Installation' })).toBeVisible();

    // Step 3: Navigate to a specific docs section using search
    // The trace captures each keystroke and the search results
    const searchButton = page.getByRole('button', { name: 'Search' });
    await searchButton.click();

    // Step 4: Verify the search dialog opens
    // The DOM snapshot in the trace shows the dialog state
    const searchInput = page.getByPlaceholder('Search docs');
    await expect(searchInput).toBeVisible();

    // Step 5: Close search and verify we're back to docs
    await page.keyboard.press('Escape');
    await expect(searchInput).not.toBeVisible();
  });

  test('check page has expected content', async ({ page }) => {
    await page.goto('https://playwright.dev/');

    // The trace captures the full page content at this point
    const heading = page.getByRole('heading', {
      name: 'Playwright enables reliable end-to-end testing for modern web apps.',
    });
    await expect(heading).toBeVisible();
  });
});

test.describe('Programmatic tracing example', () => {
  test('demonstrates context.tracing API usage', async ({ page, context }) => {
    // Note: When trace is configured in the config file, Playwright
    // automatically manages tracing. This test shows what the
    // context.tracing API does under the hood.

    await page.goto('https://playwright.dev/');
    await expect(page).toHaveTitle(/Playwright/);

    // The trace captures this navigation
    await page.getByRole('link', { name: 'Get started' }).click();

    // The trace shows the final page state
    await expect(page).toHaveURL(/.*intro/);
  });
});
