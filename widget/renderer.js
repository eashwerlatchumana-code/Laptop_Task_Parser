const CATEGORY_LABELS = {
  work: 'Work',
  study: 'Study',
  coding: 'Coding',
  ai_learning: 'AI learning',
  personal: 'Personal',
  admin: 'Admin',
  other: 'Other',
  unknown: 'Unknown',
};

const state = {
  tasks: [],
  bucket: 'current',
  modelLoaded: false,
  busy: false,
};

const els = {
  tabs: document.querySelectorAll('.tab'),
  summary: document.getElementById('summary'),
  list: document.getElementById('task-list'),
  thoughts: document.getElementById('thoughts'),
  sort: document.getElementById('sort-button'),
  switch: document.getElementById('model-switch'),
  chip: document.getElementById('model-chip'),
  chipText: document.getElementById('model-chip-text'),
  error: document.getElementById('error-area'),
};

// --- Rendering -------------------------------------------------------------

function render() {
  const visible = state.tasks.filter((task) => task.bucket === state.bucket);
  const timed = visible.filter((task) => typeof task.duration_min === 'number');
  const total = timed.reduce((sum, task) => sum + task.duration_min, 0);

  let summary = `${visible.length} task${visible.length === 1 ? '' : 's'}`;
  if (timed.length > 0) summary += ` · ${total}m`;
  els.summary.textContent = summary;

  els.list.replaceChildren();

  if (visible.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'task-empty';
    empty.textContent =
      state.bucket === 'current' ? 'Nothing in Current yet.' : 'No sidequests yet.';
    els.list.append(empty);
    return;
  }

  for (const task of visible) els.list.append(taskCard(task));
}

function taskCard(task) {
  const card = document.createElement('article');
  card.className = 'task-card';

  const body = document.createElement('div');

  const name = document.createElement('h3');
  name.className = 'task-name';
  name.textContent = task.name;

  const meta = document.createElement('div');
  meta.className = 'task-meta';

  const duration = document.createElement('span');
  duration.className = 'task-duration';
  duration.textContent = task.duration_min == null ? '—' : `${task.duration_min}m`;

  const category = document.createElement('span');
  category.className = 'task-category';
  category.textContent = CATEGORY_LABELS[task.category] || task.category;

  meta.append(duration, category);
  body.append(name, meta);

  const remove = document.createElement('button');
  remove.className = 'task-delete';
  remove.type = 'button';
  remove.textContent = '×';
  remove.setAttribute('aria-label', `Delete ${task.name}`);
  remove.addEventListener('click', () => deleteTask(task.id));

  card.append(body, remove);
  return card;
}

function updateModelUi() {
  els.switch.setAttribute('aria-checked', String(state.modelLoaded));
  els.chip.classList.toggle('is-on', state.modelLoaded);
  els.chipText.textContent = state.modelLoaded ? 'Model loaded' : 'Model off';
  els.sort.disabled = !state.modelLoaded || state.busy;
}

// --- Error strip -----------------------------------------------------------

function syncWindowHeight() {
  const height = Math.ceil(document.querySelector('.widget').getBoundingClientRect().height);
  window.widget.setHeight(height);
}

function showError(message) {
  els.error.textContent = message;
  els.error.hidden = false;
  syncWindowHeight();
}

function clearError() {
  if (els.error.hidden) return;
  els.error.textContent = '';
  els.error.hidden = true;
  syncWindowHeight();
}

// --- Backend calls ---------------------------------------------------------

async function refreshModelStatus() {
  const result = await window.widget.modelStatus();
  state.modelLoaded = Boolean(result.ok && result.data && result.data.loaded);
  updateModelUi();
}

async function refreshTasks() {
  const result = await window.widget.listTasks();
  if (!result.ok) {
    showError(result.error || 'Could not load the tasks.');
    return;
  }
  state.tasks = result.data.tasks;
  render();
}

async function deleteTask(id) {
  const result = await window.widget.deleteTask(id);
  if (!result.ok) {
    showError(result.error || 'Could not delete the task.');
    return;
  }
  state.tasks = state.tasks.filter((task) => task.id !== id);
  render();
}

// --- Events ----------------------------------------------------------------

for (const tab of els.tabs) {
  tab.addEventListener('click', () => {
    state.bucket = tab.dataset.bucket;
    for (const other of els.tabs) {
      const active = other === tab;
      other.classList.toggle('is-active', active);
      other.setAttribute('aria-selected', String(active));
    }
    render();
  });
}

els.switch.addEventListener('click', async () => {
  if (state.busy) return;
  state.busy = true;
  els.switch.disabled = true;
  updateModelUi();
  clearError();

  const result = state.modelLoaded
    ? await window.widget.unloadModel()
    : await window.widget.loadModel();
  if (!result.ok) showError(result.error || 'Could not change the model state.');

  state.busy = false;
  els.switch.disabled = false;
  await refreshModelStatus();
});

els.sort.addEventListener('click', async () => {
  const text = els.thoughts.value.trim();
  if (!text) {
    showError('Type what is on your mind first.');
    return;
  }
  if (!state.modelLoaded) {
    showError('Turn the model on to sort your thoughts.');
    return;
  }

  state.busy = true;
  updateModelUi();
  clearError();

  const result = await window.widget.parse(text);
  state.busy = false;

  if (result.ok) {
    els.thoughts.value = '';
    await refreshTasks();
  } else {
    showError(result.error || 'Could not sort the thoughts.');
  }
  updateModelUi();
});

// --- Start -----------------------------------------------------------------

async function init() {
  render();
  await refreshModelStatus();
  await refreshTasks();
}

init();
