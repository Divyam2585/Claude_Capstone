const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ request }) => {
  const tasks = await (await request.get('/api/tasks')).json();
  for (const t of tasks) await request.delete(`/api/tasks/${t.id}`);
});

test.describe('S6 web UI', () => {
  test('Add and complete a task from the UI', async ({ page }) => {
    await page.goto('/');
    await page.fill('#title', 'Ship release');
    await page.selectOption('#priority', 'HIGH');
    await page.click('#submit-btn');

    const row = page.locator('.task', { hasText: 'Ship release' });
    await expect(row).toBeVisible();
    await expect(row).toHaveClass(/p-HIGH/);

    await row.getByRole('checkbox').check();
    await expect(page.locator('.task.done', { hasText: 'Ship release' })).toBeVisible();
    await expect(page.locator('#stat-completed')).toHaveText('1');
  });

  test('UI shows validation error for blank title', async ({ page }) => {
    await page.goto('/');
    await page.click('#submit-btn');
    await expect(page.locator('#form-error')).toContainText('title');
  });

  test('UI filters by search text', async ({ page, request }) => {
    await request.post('/api/tasks', { data: { title: 'Alpha report', priority: 'HIGH' } });
    await request.post('/api/tasks', { data: { title: 'Beta chore', priority: 'LOW' } });

    await page.goto('/');
    await expect(page.locator('.task')).toHaveCount(2);
    await page.fill('#filter-q', 'alpha');
    await expect(page.locator('.task')).toHaveCount(1);
    await expect(page.locator('.task')).toContainText('Alpha report');
  });

  test('Overdue task is highlighted', async ({ page, request }) => {
    await request.post('/api/tasks', { data: { title: 'Late one', dueDate: '2020-01-01' } });
    await page.goto('/');
    await expect(page.locator('.task.overdue', { hasText: 'Late one' })).toBeVisible();
    await expect(page.locator('.badge')).toHaveText('OVERDUE');
  });
});
