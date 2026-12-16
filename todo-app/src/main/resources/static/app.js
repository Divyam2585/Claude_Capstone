const API = '/api/tasks';
const $ = (id) => document.getElementById(id);

let debounceTimer;

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...options });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = body && body.fieldErrors && body.fieldErrors.length
      ? body.fieldErrors.map((f) => `${f.field}: ${f.message}`).join('; ')
      : (body && body.message) || res.statusText;
    throw new Error(detail);
  }
  return body;
}

function buildQuery() {
  const params = new URLSearchParams();
  if ($('filter-q').value.trim()) params.set('q', $('filter-q').value.trim());
  if ($('filter-status').value) params.set('completed', $('filter-status').value);
  if ($('filter-priority').value) params.set('priority', $('filter-priority').value);
  const qs = params.toString();
  return qs ? `${API}?${qs}` : API;
}

async function refresh() {
  const [tasks, stats] = await Promise.all([api(buildQuery()), api(`${API}/stats`)]);
  $('stat-total').textContent = stats.total;
  $('stat-pending').textContent = stats.pending;
  $('stat-completed').textContent = stats.completed;
  $('stat-overdue').textContent = stats.overdue;
  renderTasks(tasks);
}

function renderTasks(tasks) {
  const list = $('task-list');
  list.replaceChildren();
  if (tasks.length === 0) {
    const empty = document.createElement('li');
    empty.className = 'empty';
    empty.textContent = 'No tasks found';
    list.append(empty);
    return;
  }
  tasks.forEach((t) => list.append(renderTask(t)));
}

function renderTask(t) {
  const li = document.createElement('li');
  li.className = `task p-${t.priority}${t.completed ? ' done' : ''}${t.overdue ? ' overdue' : ''}`;
  li.dataset.id = t.id;

  const check = document.createElement('input');
  check.type = 'checkbox';
  check.checked = t.completed;
  check.setAttribute('aria-label', `Complete ${t.title}`);
  check.addEventListener('change', async () => {
    await api(`${API}/${t.id}/complete?value=${check.checked}`, { method: 'PATCH' });
    refresh();
  });

  const main = document.createElement('div');
  main.className = 'task-main';
  const title = document.createElement('div');
  title.className = 'task-title';
  title.textContent = t.title;
  if (t.overdue) {
    const badge = document.createElement('span');
    badge.className = 'badge';
    badge.textContent = 'OVERDUE';
    title.append(badge);
  }
  const meta = document.createElement('div');
  meta.className = 'task-meta';
  meta.textContent = `${t.priority}${t.dueDate ? ' | due ' + t.dueDate : ''}${t.description ? ' | ' + t.description : ''}`;
  main.append(title, meta);

  const edit = document.createElement('button');
  edit.textContent = 'Edit';
  edit.addEventListener('click', () => startEdit(t));

  const del = document.createElement('button');
  del.textContent = 'Delete';
  del.addEventListener('click', async () => {
    await api(`${API}/${t.id}`, { method: 'DELETE' });
    refresh();
  });

  li.append(check, main, edit, del);
  return li;
}

function startEdit(t) {
  $('task-id').value = t.id;
  $('title').value = t.title;
  $('description').value = t.description || '';
  $('priority').value = t.priority;
  $('dueDate').value = t.dueDate || '';
  $('form-title').textContent = 'Edit task';
  $('submit-btn').textContent = 'Save';
  $('cancel-btn').hidden = false;
  $('title').focus();
}

function resetForm() {
  $('task-form').reset();
  $('task-id').value = '';
  $('form-title').textContent = 'Add task';
  $('submit-btn').textContent = 'Add';
  $('cancel-btn').hidden = true;
  $('form-error').textContent = '';
}

$('task-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  $('form-error').textContent = '';
  const id = $('task-id').value;
  const existing = id ? await api(`${API}/${id}`) : null;
  const payload = {
    title: $('title').value,
    description: $('description').value || null,
    priority: $('priority').value,
    dueDate: $('dueDate').value || null,
    completed: existing ? existing.completed : false,
  };
  try {
    await api(id ? `${API}/${id}` : API, { method: id ? 'PUT' : 'POST', body: JSON.stringify(payload) });
    resetForm();
    refresh();
  } catch (err) {
    $('form-error').textContent = err.message;
  }
});

$('cancel-btn').addEventListener('click', resetForm);
$('filter-status').addEventListener('change', refresh);
$('filter-priority').addEventListener('change', refresh);
$('filter-q').addEventListener('input', () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(refresh, 250);
});

refresh();
