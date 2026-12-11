import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const password = 'Northstar-browser-journey-17!';
const replacement = 'Replacement-browser-journey-52!';
const day = '2025-01-01';
const mailDir = process.env.NORTHSTAR_E2E_MAIL_DIR;

async function signup(page: Page) {
  const username = 'e2e-' + randomUUID();
  const email = username + '@example.test';
  await page.goto('/signup');
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Display name').fill('Synthetic Planner');
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password').fill(password);
  await page.getByRole('button', { name: 'Create your account' }).click();
  await expect(page).toHaveURL(/\/app\/onboarding$/);
  return { username, email };
}

async function login(page: Page, username: string, value = password) {
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(value);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
}

async function finishOnboarding(page: Page) {
  for (let step = 1; step <= 5; step++) {
    await expect(page.getByText(`Step ${step} of 6`)).toBeVisible();
    await page.getByRole('button', { name: step <= 2 ? 'Save and continue' : 'Continue', exact: true }).click();
  }
  await expect(page.getByText('Step 6 of 6')).toBeVisible();
  await page.getByRole('button', { name: 'Finish setup' }).click();
  await expect(page).toHaveURL(/\/app$/);
}

test('journeys A–E and G use persistent owner-scoped PostGIS records', async ({ page, browser }, info) => {
  test.setTimeout(90_000);
  await page.setViewportSize({ width: 390, height: 900 });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('financial decision');
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations).toEqual([]);
  await page.screenshot({ path: info.outputPath('home-mobile.png'), fullPage: true });
  await page.goto('/app/profile');
  await expect(page).toHaveURL(/\/login\?next=/);
  const { username } = await signup(page);
  await finishOnboarding(page);
  await expect(page.getByText('Welcome, Synthetic Planner')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Household snapshot' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: info.outputPath('dashboard-mobile.png'), fullPage: true });
  await page.setViewportSize({ width: 1440, height: 900 });

  await page.getByRole('link', { name: 'Profile & settings', exact: true }).click();
  await page.getByLabel('Display name').fill('Reopened Planner');
  await page.getByLabel('Preferred city').fill('Ogden, UT');
  await page.getByLabel('Default simulation horizon in months').fill('60');
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByText('Changes saved.')).toBeVisible();
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page).toHaveURL(/5178\/$/);
  await page.goto('/app/profile');
  await expect(page).toHaveURL(/\/login\?next=/);
  await login(page, username);
  await expect(page).toHaveURL(/\/app\/profile$/);
  await expect(page.getByLabel('Preferred city')).toHaveValue('Ogden, UT');

  await page.goto('/app/simulator?example=housing');
  await expect(page.getByRole('region', { name: 'Simulation results' })).toContainText('Illustrative example');
  await page.getByLabel('Home price').fill('430000');
  await page.getByRole('button', { name: 'Run comparison' }).click();
  await expect(page.getByText('Projection updated.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Save comparison', exact: true })).toHaveCount(0);

  await page.getByRole('link', { name: 'My finances' }).click();
  const newRow = page.getByRole('form', { name: 'New row' }).first();
  await newRow.getByLabel('Name', { exact: true }).fill('Private salary fixture');
  await expect(page.getByRole('form', { name: 'New row' })).toHaveCount(2);
  await newRow.getByLabel('Amount', { exact: true }).fill('4200.125');
  await newRow.getByLabel('Day of month').fill('15');
  const incomeCreated = page.waitForResponse(response => response.url().endsWith('/api/customer/income/') &&
    response.request().method() === 'POST' && response.status() === 201);
  await newRow.getByRole('button', { name: 'Save row' }).click();
  const { id: incomeId } = await (await incomeCreated).json();
  await expect(page.getByRole('button', { name: 'Edit Private salary fixture' })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Edit Private salary fixture' })).toBeVisible();
  await page.getByRole('button', { name: 'Expenses', exact: true }).click();
  await newRow.getByLabel('Name', { exact: true }).fill('Private rent fixture');
  await newRow.getByLabel('Amount', { exact: true }).fill('1100');
  await newRow.getByLabel('Day of month').fill('1');
  await newRow.getByLabel('Category').selectOption('housing_rent');
  await newRow.getByRole('button', { name: 'Save row' }).click();
  await expect(page.getByRole('button', { name: 'Edit Private rent fixture' })).toBeVisible();
  await page.reload();
  await page.getByRole('button', { name: 'Expenses', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Edit Private rent fixture' })).toBeVisible();
  await page.getByRole('button', { name: 'Accounts & balances', exact: true }).click();
  await newRow.getByLabel('Account name').fill('Private savings fixture');
  await newRow.getByLabel('Account type').selectOption('savings');
  await newRow.getByLabel('Balance', { exact: true }).fill('10000');
  await newRow.getByLabel('Balance date').fill(day);
  await newRow.getByRole('button', { name: 'Save row' }).click();
  await expect(page.getByRole('button', { name: 'Edit Private savings fixture' })).toBeVisible();
  await expect(page.getByText('$10,000.00')).toBeVisible();
  await page.getByRole('button', { name: 'Balance history for Private savings fixture' }).click();
  await expect(page.getByRole('heading', { name: 'Balance history' })).toBeVisible();

  await page.getByRole('link', { name: 'Goals', exact: true }).click();
  await page.getByRole('button', { name: 'Add goal' }).click();
  await page.getByLabel('Name', { exact: true }).fill('Emergency reserve fixture');
  await page.getByLabel('Target amount').fill('5000');
  await page.getByLabel('Current progress amount').fill('250');
  await page.getByRole('button', { name: 'Save goal' }).click();
  await expect(page.getByText('Emergency reserve fixture')).toBeVisible();
  await page.getByRole('button', { name: 'Edit', exact: true }).click();
  await page.getByLabel('Target amount').fill('6000');
  await page.getByRole('button', { name: 'Save goal' }).click();
  await expect(page.getByText('$6,000.00')).toBeVisible();
  await page.reload();
  await expect(page.getByText('$6,000.00')).toBeVisible();

  await page.getByRole('link', { name: 'Simulator', exact: true }).click();
  await page.getByRole('button', { name: 'Use my finances' }).click();
  await expect(page.getByLabel('Monthly rent')).toHaveValue('1100.00');
  await expect(page.getByLabel('Available cash')).toHaveValue('10000.00');
  let previews = 0;
  page.on('request', request => {
    if (request.url().endsWith('/api/simulation/v1/preview/')) previews++;
  });
  await page.getByRole('button', { name: 'Run simulation' }).click();
  await expect(page.getByText('Projection updated.')).toBeVisible();
  expect(previews).toBe(1);
  await page.getByLabel('Available cash').fill('12000');
  await expect(page.getByText('Inputs changed')).toBeVisible();
  expect(previews).toBe(1);
  await page.getByRole('button', { name: 'Run simulation' }).click();
  await expect(page.getByText('Projection updated.')).toBeVisible();
  await page.getByRole('button', { name: 'Save Continue renting' }).click();
  const dialog = page.getByRole('dialog', { name: 'Save scenario' });
  await dialog.getByLabel('Scenario name').fill('Private projection fixture');
  await dialog.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText('Scenario saved.')).toBeVisible();
  await page.getByRole('link', { name: 'Saved scenarios' }).click();
  await page.getByRole('article').filter({ hasText: 'Private projection fixture' }).getByRole('button', { name: 'Open', exact: true }).click();
  await expect(page.getByText('Opened revision 1.')).toBeVisible();
  await expect(page.getByRole('region', { name: 'Simulation results' })).toBeVisible();
  await page.screenshot({ path: info.outputPath('projection-desktop.png'), fullPage: true });
  await page.getByText('More tools', { exact: true }).click();
  await page.getByRole('button', { name: 'Stress test', exact: true }).click();
  await page.getByRole('button', { name: 'Run stress test' }).click();
  await expect(page.getByText('Ending liquid assets change')).toBeVisible();
  await page.getByRole('button', { name: 'Scenarios', exact: true }).click();
  await page.getByRole('button', { name: 'Add scenario' }).click();
  await page.getByRole('button', { name: 'Run comparison' }).click();
  await expect(page.getByText('Projection updated.')).toBeVisible();
  await page.getByRole('button', { name: 'Save comparison', exact: true }).click();
  const comparisonDialog = page.getByRole('dialog', { name: 'Save comparison' });
  await comparisonDialog.getByLabel('Scenario name').fill('Private comparison fixture');
  await comparisonDialog.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText('Comparison saved.')).toBeVisible();
  await page.getByRole('link', { name: 'Saved scenarios' }).click();
  await page.getByRole('listitem').filter({ hasText: 'Private comparison fixture' })
    .getByRole('button', { name: 'Open comparison' }).click();
  await expect(page.getByText('Opened comparison “Private comparison fixture”.')).toBeVisible();

  const stranger = await browser.newContext();
  try {
    const other = await stranger.newPage();
    await signup(other);
    const response = await other.request.get(`http://127.0.0.1:5178/api/customer/income/${incomeId}/`);
    expect(response.status()).toBe(404);
    expect(await response.text()).not.toContain('Private salary fixture');
    expect(await page.evaluate(() => ({
      local: Object.keys(localStorage), session: Object.keys(sessionStorage),
    }))).toEqual({ local: [], session: [] });
  } finally {
    await stranger.close();
  }
  const secondTab = await page.context().newPage();
  await secondTab.goto('/app');
  await expect(secondTab.getByText('Welcome, Reopened Planner')).toBeVisible();
  await secondTab.getByRole('button', { name: 'Sign out' }).click();
  await expect(page).toHaveURL(/\/login\?next=/);
  await expect(page.getByRole('region', { name: 'Simulation results' })).toHaveCount(0);
  await login(page, username);
  await expect(page).toHaveURL(/\/app\/simulator$/);
  await page.getByRole('link', { name: 'Profile & settings', exact: true }).click();
  await page.getByRole('link', { name: 'Account security', exact: true }).click();
  const downloadSection = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Export your data' }) });
  await downloadSection.getByLabel('Current password').fill(password);
  const fileDownloaded = page.waitForEvent('download');
  await downloadSection.getByRole('button', { name: 'Download data' }).click();
  expect((await fileDownloaded).suggestedFilename()).toBe('northstar-data.json');
  const deleteSection = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Delete your account' }) });
  await deleteSection.getByLabel('Current password').fill(password);
  await deleteSection.getByRole('checkbox').check();
  await deleteSection.getByRole('button', { name: 'Delete account' }).click();
  await expect(page).toHaveURL(/5178\/$/);
  await page.goto('/login');
  await login(page, username);
  await expect(page.getByText('Invalid credentials.')).toBeVisible();
});

test('journey F delivers a development email and accepts the reset once', async ({ page }) => {
  test.skip(!mailDir, 'Set NORTHSTAR_E2E_MAIL_DIR to the isolated API mail directory.');
  const { username, email } = await signup(page);
  await page.goto('/forgot-password');
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Email').fill(email);
  await page.getByRole('button', { name: 'Send reset link' }).click();
  await expect(page.getByText('If those details match an account')).toBeVisible();
  let resetLink = '';
  await expect.poll(async () => {
    for (const name of await readdir(mailDir!)) {
      const message = await readFile(join(mailDir!, name), 'utf8');
      if (!message.includes(email)) continue;
      const match = message.match(/http:\/\/127\.0\.0\.1:5178\/reset-password#\d+\/[\w-]+/);
      if (match) resetLink = match[0];
    }
    return resetLink;
  }).toMatch(/\/reset-password#/);
  await page.goto(resetLink);
  await expect(page).toHaveURL(/\/reset-password$/);
  await page.getByLabel('Password', { exact: true }).fill(replacement);
  await page.getByLabel('Confirm password').fill(replacement);
  await page.getByRole('button', { name: 'Update password' }).click();
  await expect(page.getByText('Password changed. Sign in with your new password.')).toBeVisible();
  await page.getByRole('link', { name: 'Back to sign in' }).click();
  await login(page, username, replacement);
  await expect(page).toHaveURL(/\/app\/onboarding$/);
});
