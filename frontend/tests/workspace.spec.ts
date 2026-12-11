import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const session = {
  authenticated: true,
  csrf_token: 'browser-fixture',
  user: { id: 1, username: 'fixture' },
};
const profile = {
  preferred_name: 'Test Planner',
  email: 'fixture@example.test',
  timezone: 'America/Denver',
  preferred_location: 'Salt Lake City, UT',
  base_currency: 'USD',
  default_horizon_months: 60,
  onboarding_state: 'complete',
};
const rows = { count: 0, results: [], previous: null, next: null };
const wcag = ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'];

async function useWorkspace(page: Page, withMarket: boolean) {
  await page.route('**/api/customer/session/', (route) => route.fulfill({ json: session }));
  await page.route('**/api/customer/profile/', (route) => route.fulfill({ json: profile }));
  await page.route('**/market/series/?*', async (route) => {
    const query = new URL(route.request().url()).searchParams;
    const eligible = withMarket && query.get('kind') === 'home_value';
    const geography = { id: '27', name: 'Salt Lake City', level: 'city' };
    const series = {
      kind: 'home_value',
      series_id: '49',
      definition: 'Typical home value',
      source_name: 'Synthetic market source',
      release_id: '3',
      unit: 'usd_home_value',
      frequency: 'monthly',
      segment: 'all',
      seasonal_adjustment: 'adjusted',
      geography,
      display_geography: geography,
    };
    await route.fulfill({ json: { series: eligible ? [series] : [], next_after: null } });
  });
}

test('classroom example opens publicly and switches between real engine outputs', async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 320, height: 844 });
  const requests: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/')) requests.push(request.url());
  });
  await page.goto('/');
  await page.getByRole('link', { name: 'Try an example' }).click();
  await expect(page).toHaveURL(/\/example$/);
  const results = page.getByRole('region', { name: 'Simulation results' });
  await expect(results.getByText('Rent and invest').first()).toBeVisible();
  await expect(page.getByText('$420,000', { exact: true })).toBeVisible();
  await page.getByLabel('Example comparison').selectOption('savings');
  await expect(results.getByText('Invest the surplus').first()).toBeVisible();
  await page.getByLabel('Example comparison').selectOption('goals');
  await expect(results.getByText('Pay debt faster').first()).toBeVisible();
  await page.getByRole('button', { name: 'Try another example' }).click();
  await expect(page.getByLabel('Example comparison')).not.toHaveValue('goals');
  await expect(results.getByRole('button', { name: /^Save / })).toHaveCount(0);
  expect(requests).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).withTags(wcag).analyze()).violations).toEqual([]);
  await page.screenshot({ path: info.outputPath('classroom-mobile.png'), fullPage: true });
  const choice = await page.getByLabel('Example comparison').inputValue();
  await page.route('**/api/customer/session/', (route) =>
    route.fulfill({ json: { authenticated: false } }),
  );
  await page.getByRole('link', { name: 'Open the Simulator to edit inputs' }).click();
  await expect(page).toHaveURL(/\/login\?next=/);
  expect(new URL(page.url()).searchParams.get('next')).toBe('/app/simulator?example=' + choice);
});

test('monthly finance entries grow inline and keep personal records separate from examples', async ({
  page,
}, info) => {
  await useWorkspace(page, false);
  let created: Record<string, unknown> | undefined;
  await page.route('**/api/customer/income/**', async (route) => {
    if (route.request().method() === 'POST') {
      created = { ...route.request().postDataJSON(), id: 11 };
      await route.fulfill({ status: 201, json: created });
    } else {
      await route.fulfill({ json: created ? { ...rows, count: 1, results: [created] } : rows });
    }
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/app/finances');
  const entry = page.getByRole('form', { name: 'New row' }).first();
  const name = entry.getByLabel('Name', { exact: true });
  await name.focus();
  await page.keyboard.type('Salary');
  await expect(name).toBeFocused();
  await expect(page.getByRole('form', { name: 'New row' })).toHaveCount(2);
  await entry.getByLabel('Amount', { exact: true }).fill('3500.125');
  await entry.getByLabel('Day of month').fill('15');
  await entry.getByRole('button', { name: 'Save row' }).click();
  await expect(page.getByRole('button', { name: 'Edit Salary' })).toBeVisible();
  expect(created).toMatchObject({
    amount: '3500.125',
    cadence: 'monthly',
    day_of_month: 15,
    end_on: null,
  });
  await expect(page.getByRole('link', { name: 'Housing Explorer' })).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).withTags(wcag).analyze()).violations).toEqual([]);
  await page.screenshot({ path: info.outputPath('finance-mobile.png'), fullPage: true });
  await page.getByRole('link', { name: 'Simulator', exact: true }).click();
  await page.getByRole('button', { name: 'Load example' }).click();
  await expect(page.getByRole('region', { name: 'Simulation results' })).toContainText(
    'Illustrative example',
  );
  await expect(page.getByLabel('Home price')).toHaveValue('420000.00');
  await page.getByLabel('Example comparison').selectOption('savings');
  await expect(page.getByRole('region', { name: 'Simulation results' })).toContainText(
    'Invest the surplus',
  );
  await page.goto('/app/settings');
  await expect(page).toHaveURL(/\/app\/profile$/);
  await expect(page.getByLabel('Preferred city')).toHaveValue('Salt Lake City, UT');
  await expect(page.getByLabel('Default simulation horizon in months')).toHaveValue('60');
});

test('Housing Explorer transfers an eligible geographic series as an editable estimate', async ({
  page,
}, info) => {
  await useWorkspace(page, true);
  await page.route('**/market/history/?*', async (route) => {
    const query = new URL(route.request().url()).searchParams;
    expect(query.get('series_id')).toBe('49');
    expect(query.get('geography_id')).toBe('27');
    await route.fulfill({
      json: {
        series: { status: 'available', release_id: '3' },
        historical_assumptions: { status: 'unavailable' },
        observations: [{ reference_date: '2025-11-01', value: '456789.123450000000000000' }],
      },
    });
  });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/app/profile');
  await page.getByRole('link', { name: 'Housing Explorer' }).click();
  await expect(page.getByLabel('City, ZIP code, or area')).toHaveValue('27');
  await expect(page.getByText('$456,789.12').first()).toBeVisible();
  await expect(page.getByText(/Source area Salt Lake City/)).toBeVisible();
  expect((await new AxeBuilder({ page }).withTags(wcag).analyze()).violations).toEqual([]);
  await page.screenshot({ path: info.outputPath('housing-desktop.png'), fullPage: true });
  await page.getByRole('link', { name: 'Use as a starting estimate' }).click();
  await expect(page.getByLabel('Home price')).toHaveValue('456789.12');
  await expect(page.getByText(/Synthetic market source · Nov 2025/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Run comparison' })).toBeVisible();
});
