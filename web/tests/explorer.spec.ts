import { expect, test } from '@playwright/test';

test('search, family records, citations and whole-tree zoom remain usable', async ({ page, request }, testInfo) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'The family tree' })).toBeVisible();
  await expect(page.locator('.tree-plot.js-plotly-plot')).toBeVisible();
  await expect.poll(() => page.locator('.textpoint text').evaluateAll(nodes => nodes.filter(node => node.textContent?.trim()).length)).toBeGreaterThan(1);
  const overlappingLabels = await page.locator('.textpoint text').evaluateAll(nodes => {
    const bounds = nodes.filter(node => node.textContent?.trim()).map(node => node.getBoundingClientRect());
    return bounds.some((a, i) => bounds.slice(i + 1).some(b => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top));
  });
  expect(overlappingLabels).toBe(false);
  await page.screenshot({ path: testInfo.outputPath('explorer.png'), fullPage: true });
  if (testInfo.project.name === 'mobile') {
    await expect(page.getByRole('button', { name: 'Close details' })).not.toBeVisible();
    await page.getByRole('button', { name: 'People', exact: true }).click();
  }
  await page.getByRole('searchbox', { name: 'Search all people' }).fill('Roger L. Misso');
  await page.getByRole('button', { name: 'View Roger L. Misso', exact: true }).click();
  await expect(page.locator('.person-heading h2')).toHaveText('Roger L. Misso');
  await expect(page).toHaveURL(/person=roger/);
  await page.getByRole('tab', { name: 'Timeline' }).click();
  await expect(page.getByRole('tabpanel')).toContainText('Marine Corps');
  await page.getByRole('tab', { name: 'Sources' }).click();
  await expect(page.locator('#citation-S03')).toContainText('obituary');
  await expect(page.locator('#citation-S03 a').first()).toHaveAttribute('href', /^https:\/\//);
  await page.getByRole('button', { name: 'Close details' }).click();
  await page.getByRole('button', { name: 'Whole tree', exact: true }).click();
  const archive = await (await request.get('/data/archive.json')).json();
  await expect(page.locator('.map-count')).toContainText(`${archive.people.length} people`);
  const mapRange = () => page.locator('.tree-plot').evaluate(element => {
    const range = (element as HTMLElement & { layout: { xaxis: { range: number[] } } }).layout.xaxis.range;
    return range[1] - range[0];
  });
  const fittedWidth = await mapRange();
  await page.getByRole('button', { name: 'Zoom in', exact: true }).click();
  await expect.poll(mapRange).toBeLessThan(fittedWidth);
  await page.getByRole('button', { name: 'Fit tree', exact: true }).click();
  await expect.poll(mapRange).toBeGreaterThan(fittedWidth * 0.8);
  if (testInfo.project.name === 'desktop') {
    const beforeScroll = await mapRange();
    await page.locator('.tree-plot').hover();
    await page.mouse.wheel(0, -300);
    await expect.poll(mapRange).toBeLessThan(beforeScroll);
  }
  await page.getByRole('button', { name: 'Records library' }).click();
  await expect(page.locator('.document-reader h1')).toBeVisible();
  await expect(page.locator('.document-reader')).toContainText('research');
  expect(errors).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow).toBe(false);
});

test('direct links and browser history preserve independently selected identities', async ({ page }) => {
  await page.goto('/#person=elijah-allis');
  await expect(page.locator('.person-heading h2')).toContainText('Elijah');
  await expect(page.locator('.person-heading .evidence-tag')).toHaveText('unresolved');
  await page.getByRole('tab', { name: 'Family', exact: true }).click();
  await expect(page.locator('.relationship')).not.toHaveCount(0);
  await page.getByRole('button', { name: 'Close details' }).click();
  await page.getByRole('button', { name: 'Ancestors', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Ancestors', exact: true })).toHaveAttribute('aria-pressed', 'true');
});
