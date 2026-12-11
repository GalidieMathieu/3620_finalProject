import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('financial controls preserve empty inputs and convert display percent only', async ({
  page,
}) => {
  await page.goto('/__components');
  await page.getByLabel('Emergency savings').fill('123.45');
  await expect(page.getByLabel('Emergency savings')).toHaveValue('123.45');
  await page.getByLabel('Annual savings rate').fill('5');
  await expect(page.getByLabel('Rate transport value')).toHaveText('0.05000000');
  await page.getByLabel('Annual savings rate').fill('');
  await expect(page.getByLabel('Rate transport value')).toHaveText('Empty');
});

test('dialog contains keyboard focus, closes on Escape and restores its trigger', async ({
  page,
}) => {
  await page.goto('/__components');
  const trigger = page.getByRole('button', { name: 'Review scenario', exact: true });
  await trigger.click();
  const dialog = page.getByRole('dialog', { name: 'Review synthetic scenario' });
  await expect(dialog).toBeVisible();
  const close = dialog.getByRole('button', { name: 'Close dialog' });
  const returnToInputs = dialog.getByRole('button', { name: 'Return to inputs' });
  await expect(close).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(returnToInputs).toBeFocused();
  // Chromium can move focus to browser chrome between dialog controls.
  // Dialog modality must still prevent focus on any background page control.
  for (let i = 0; i < 5; i++) {
    await page.keyboard.press('Tab');
    expect(
      await dialog.evaluate((node) => {
        const active = document.activeElement;
        return active === document.body || node.contains(active);
      }),
    ).toBe(true);
  }
  await close.focus();
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expect(trigger).toBeFocused();
});

for (const width of [1440, 390, 320]) {
  test(`gallery accessibility and reflow at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/__components');
    await page.evaluate(() => document.fonts.ready);
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
          .analyze()
      ).violations,
    ).toEqual([]);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
    ).toBe(true);
    await page.screenshot({ path: testInfo.outputPath(`gallery-${width}.png`), fullPage: true });
  });
}
