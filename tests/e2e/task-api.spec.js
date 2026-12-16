const { test, expect } = require('@playwright/test');

async function clearTasks(request) {
  const tasks = await (await request.get('/api/tasks')).json();
  for (const t of tasks) await request.delete(`/api/tasks/${t.id}`);
}

function isoDate(offsetDays) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

test.beforeEach(async ({ request }) => clearTasks(request));

test.describe('S1 validation', () => {
  test('Reject a task with a blank title', async ({ request }) => {
    const res = await request.post('/api/tasks', { data: { title: '   ' } });
    expect(res.status()).toBe(400);
    const body = await res.json();
    expect(body.fieldErrors.map((f) => f.field)).toContain('title');
  });

  test('Unknown task returns structured 404', async ({ request }) => {
    const res = await request.get('/api/tasks/987654');
    expect(res.status()).toBe(404);
    expect((await res.json()).status).toBe(404);
  });
});

test.describe('S2 priority', () => {
  test('Priority defaults to MEDIUM', async ({ request }) => {
    const res = await request.post('/api/tasks', { data: { title: 'Write docs' } });
    expect(res.status()).toBe(201);
    expect((await res.json()).priority).toBe('MEDIUM');
  });

  test('Reject an invalid priority', async ({ request }) => {
    const res = await request.post('/api/tasks', { data: { title: 'x', priority: 'URGENT' } });
    expect(res.status()).toBe(400);
  });
});

test.describe('S3 overdue', () => {
  const cases = [
    { title: 'past pending', offset: -2, completed: false, overdue: true },
    { title: 'past done', offset: -2, completed: true, overdue: false },
    { title: 'future', offset: 3, completed: false, overdue: false },
  ];
  for (const c of cases) {
    test(`Overdue flag: ${c.title}`, async ({ request }) => {
      const res = await request.post('/api/tasks', {
        data: { title: c.title, dueDate: isoDate(c.offset), completed: c.completed },
      });
      expect((await res.json()).overdue).toBe(c.overdue);
    });
  }
});

test.describe('S4 filter and search', () => {
  test('Filter by priority, status and search text', async ({ request }) => {
    const seed = [
      { title: 'Alpha report', priority: 'HIGH', completed: false },
      { title: 'Alpha chore', priority: 'LOW', completed: false },
      { title: 'Beta report', priority: 'HIGH', completed: true },
    ];
    for (const s of seed) await request.post('/api/tasks', { data: s });

    const res = await request.get('/api/tasks?priority=HIGH&q=report&completed=false');
    const tasks = await res.json();
    expect(tasks.map((t) => t.title)).toEqual(['Alpha report']);
  });
});

test.describe('S5 statistics', () => {
  test('Statistics summarise tasks', async ({ request }) => {
    await request.post('/api/tasks', { data: { title: 'a', priority: 'HIGH' } });
    await request.post('/api/tasks', { data: { title: 'b', priority: 'LOW', completed: true } });
    const stats = await (await request.get('/api/tasks/stats')).json();
    expect(stats).toMatchObject({ total: 2, completed: 1, pending: 1 });
  });
});
