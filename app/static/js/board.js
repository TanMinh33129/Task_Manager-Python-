// Kéo thả Kanban 
(function () {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const board = document.getElementById('board');
  if (!board) return;
  let dragged = null;

  function save(list) {
    const ids = Array.from(list.querySelectorAll('.task-card')).map(c => Number(c.dataset.id));
    if (!ids.length) return Promise.resolve();
    return fetch('/api/v1/tasks/reorder', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
      body: JSON.stringify({ status: list.dataset.status, ids: ids }),
    }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); });
  }

  function updateCounts() {
    board.querySelectorAll('.kanban-col').forEach(col => {
      col.querySelector('.badge').textContent = col.querySelectorAll('.task-card').length;
    });
  }

  function afterElement(list, y) {
    const cards = [...list.querySelectorAll('.task-card:not(.dragging)')];
    return cards.reduce((closest, el) => {
      const box = el.getBoundingClientRect();
      const offset = y - box.top - box.height / 2;
      return offset < 0 && offset > closest.offset ? { offset, el } : closest;
    }, { offset: Number.NEGATIVE_INFINITY }).el;
  }

  board.addEventListener('dragstart', e => {
    const card = e.target.closest('.task-card');
    if (!card) return;
    dragged = card;
    card.classList.add('dragging');
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', card.dataset.id);
  });
  board.addEventListener('dragend', () => {
    if (dragged) dragged.classList.remove('dragging');
    board.querySelectorAll('.drag-over').forEach(l => l.classList.remove('drag-over'));
    dragged = null;
  });
  board.addEventListener('dragover', e => {
    const list = e.target.closest('.kanban-list');
    if (!list || !dragged) return;
    e.preventDefault();
    list.classList.add('drag-over');
    const after = afterElement(list, e.clientY);
    if (after) list.insertBefore(dragged, after); else list.appendChild(dragged);
  });
  board.addEventListener('dragleave', e => {
    const list = e.target.closest('.kanban-list');
    if (list && !list.contains(e.relatedTarget)) list.classList.remove('drag-over');
  });
  board.addEventListener('drop', e => {
    const list = e.target.closest('.kanban-list');
    if (!list || !dragged) return;
    e.preventDefault();
    list.classList.remove('drag-over');
    updateCounts();

    save(list).catch(() => { alert('Không lưu được thay đổi, trang sẽ tải lại.'); location.reload(); });
  });
})();


(function () {
  const el = document.getElementById('weather');
  if (!el) return;
  fetch('/api/v1/weather', { credentials: 'same-origin' })
    .then(r => r.ok ? r.json() : Promise.reject())
    .then(w => { el.textContent = `🌤 ${w.city}: ${w.temperature}°C — ${w.description}`; })
    .catch(() => { el.remove(); });
})();
