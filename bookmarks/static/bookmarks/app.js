/* ══════════════════════════════════════════════════════════════
   The Stacks — vanilla-JS client for the Day 12 ViewSet API.
   Every control below maps to a query param one DRF backend already
   understands; every button is one ViewSet endpoint or @action.
   ══════════════════════════════════════════════════════════════ */
'use strict';

const API = '/api';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

// Fixed muted palette, keyed by tag slug — mirrors the CSS custom props.
const TAG_COLORS = {
  python: '#3f6ea5', django: '#2f7d4f', javascript: '#b07a1e', css: '#a24a6d',
  devops: '#2f7d8a', career: '#6b4f9e', reading: '#b0472e', ai: '#43403a',
  databases: '#8a6a3a', tools: '#4c7d6d',
};
const tagColor = (slug) => TAG_COLORS[slug] || '#8c877c';

// ── CSRF (Django sets the cookie; unsafe methods must echo it) ──────
function getCookie(name) {
  const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
  return m ? m.pop() : '';
}
const CSRF = () => getCookie('csrftoken');

async function api(path, { method = 'GET', body } = {}) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  if (method !== 'GET') opts.headers['X-CSRFToken'] = CSRF();
  const res = await fetch(path, opts);
  const data = res.status === 204 ? null
    : (res.headers.get('content-type') || '').includes('application/json')
      ? await res.json() : null;
  if (!res.ok) throw { status: res.status, data };
  return data;
}

// ── State ───────────────────────────────────────────────────────────
const state = { search: '', status: '', tag: '', favorite: false,
  ordering: '-created', page: 1, selecting: false, selected: new Set() };
let TAGS = [];

// ── Elements ────────────────────────────────────────────────────────
const grid = $('#grid'), pager = $('#pager');
const toastEl = $('#toast');
let toastTimer;
function toast(msg, isErr = false) {
  toastEl.textContent = msg;
  toastEl.className = 'toast show' + (isErr ? ' err' : '');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (toastEl.className = 'toast'), 2600);
}

// ── Stats ───────────────────────────────────────────────────────────
async function loadStats() {
  try {
    const s = await api(`${API}/bookmarks/stats/`);
    $('#stTotal').textContent = s.total;
    $('#stFav').textContent = s.favorites;
    $('#stUnread').textContent = s.unread;
    $('#stClicks').textContent = s.total_clicks.toLocaleString();
    $('#stDomain').textContent = s.top_domains.length ? s.top_domains[0].domain : '—';
  } catch { /* stats are decorative — never block the grid */ }
}

// ── Tags → shelves + picker ─────────────────────────────────────────
async function loadTags() {
  TAGS = await api(`${API}/tags/`);
  const row = $('#shelfRow');
  row.innerHTML = '';
  const all = document.createElement('button');
  all.className = 'shelf all' + (state.tag === '' ? ' active' : '');
  all.textContent = 'All';
  all.onclick = () => { state.tag = ''; state.page = 1; render(); };
  row.appendChild(all);
  for (const t of TAGS) {
    const b = document.createElement('button');
    b.className = 'shelf' + (state.tag === t.slug ? ' active' : '');
    b.style.setProperty('--dot', tagColor(t.slug));
    b.innerHTML = `${t.name} <span class="n">${t.bookmark_count}</span>`;
    b.onclick = () => {
      state.tag = state.tag === t.slug ? '' : t.slug;
      state.page = 1; render();
    };
    row.appendChild(b);
  }
}

// ── Build the query string from state ───────────────────────────────
function queryString() {
  const p = new URLSearchParams();
  if (state.search) p.set('search', state.search);
  if (state.status) p.set('status', state.status);
  if (state.tag) p.set('tag', state.tag);
  if (state.favorite) p.set('is_favorite', 'true');
  if (state.ordering) p.set('ordering', state.ordering);
  if (state.page > 1) p.set('page', state.page);
  return p.toString();
}

// ── Card rendering ──────────────────────────────────────────────────
function statusPill(bm) {
  return `<span class="status-pill ${bm.status}">${bm.status_display}</span>`;
}
function cardHTML(bm) {
  const letter = (bm.domain || bm.title || '?')[0].toUpperCase();
  const favColor = tagColor(bm.tags[0] ? bm.tags[0].slug : '');
  const tags = bm.tags.map(t =>
    `<span class="tag-chip" style="--dot:${tagColor(t.slug)}">${t.name}</span>`).join('');
  const right = state.selecting
    ? `<span class="sel-box">✓</span>`
    : statusPill(bm);
  return `
    <article class="bm-card${state.selected.has(bm.id) ? ' selected' : ''}" data-id="${bm.id}">
      <div class="card-top">
        <span class="favicon" style="--dot:${favColor}">${letter}</span>
        <span class="domain-line"><span class="dom">${bm.domain || '—'}</span></span>
        ${right}
      </div>
      <h3 class="bm-title"><a href="${bm.url}" target="_blank" rel="noopener" data-visit="${bm.id}">${escapeHTML(bm.title)}</a></h3>
      <p class="bm-desc${bm.description ? '' : ' none'}">${bm.description ? escapeHTML(bm.description) : 'No note.'}</p>
      <div class="bm-tags">${tags}</div>
      <div class="card-foot">
        <span class="clicks">${bm.clicks} click${bm.clicks === 1 ? '' : 's'}</span>
        <span class="card-actions">
          <button class="icon-link star ${bm.is_favorite ? 'on' : ''}" data-fav="${bm.id}" title="Toggle favorite">${bm.is_favorite ? '★' : '☆'}</button>
          <button class="icon-link" data-edit="${bm.id}" title="Edit">✎</button>
          <button class="icon-link" data-del="${bm.id}" title="Delete">🗑</button>
        </span>
      </div>
    </article>`;
}
function escapeHTML(s) {
  return s.replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ── Main render — fetch + paint the grid ────────────────────────────
let CARDS = [];
async function render() {
  syncControls();
  grid.innerHTML = Array(6).fill('<div class="skeleton"></div>').join('');
  $('#emptyState').hidden = true;
  pager.hidden = true;
  try {
    const qs = queryString();
    const data = await api(`${API}/bookmarks/${qs ? '?' + qs : ''}`);
    CARDS = data.results;
    $('#resultCount').textContent =
      `${data.count} bookmark${data.count === 1 ? '' : 's'}`
      + (state.tag ? ` · #${state.tag}` : '')
      + (state.search ? ` · “${state.search}”` : '');
    if (!data.results.length) {
      grid.innerHTML = '';
      $('#emptyState').hidden = false;
    } else {
      grid.innerHTML = data.results.map(cardHTML).join('');
    }
    // Pagination straight from DRF's PageNumberPagination envelope.
    const pages = Math.max(1, Math.ceil(data.count / 9));
    pager.hidden = pages <= 1;
    $('#pageInfo').textContent = `Page ${state.page} of ${pages}`;
    $('#prevPage').disabled = !data.previous;
    $('#nextPage').disabled = !data.next;
  } catch (e) {
    grid.innerHTML = '';
    toast('Could not load bookmarks.', true);
  }
}

function syncControls() {
  $$('.shelf').forEach(s => s.classList.toggle('active',
    (s.classList.contains('all') && !state.tag) ||
    s.textContent.trim().startsWith(state.tag)));
}

// ── Toolbar wiring ──────────────────────────────────────────────────
let searchTimer;
$('#searchInput').addEventListener('input', (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.search = e.target.value.trim(); state.page = 1; render();
  }, 220);
});
$('#statusFilter').addEventListener('change', e => {
  state.status = e.target.value; state.page = 1; render();
});
$('#orderSelect').addEventListener('change', e => {
  state.ordering = e.target.value; state.page = 1; render();
});
$('#favToggle').addEventListener('change', e => {
  state.favorite = e.target.checked; state.page = 1; render();
});
$('#prevPage').addEventListener('click', () => { state.page--; render(); scrollUp(); });
$('#nextPage').addEventListener('click', () => { state.page++; render(); scrollUp(); });
const scrollUp = () => window.scrollTo({ top: 260, behavior: 'smooth' });

// ── Grid delegation (favorite / edit / delete / select / visit) ─────
grid.addEventListener('click', async (e) => {
  const card = e.target.closest('.bm-card');
  if (!card) return;
  const id = Number(card.dataset.id);

  // Selection mode: clicking the card toggles selection.
  if (state.selecting && !e.target.closest('a')) {
    toggleSelect(id, card); return;
  }
  const favBtn = e.target.closest('[data-fav]');
  const editBtn = e.target.closest('[data-edit]');
  const delBtn = e.target.closest('[data-del]');
  const link = e.target.closest('[data-visit]');

  if (favBtn) {
    e.preventDefault();
    const bm = await api(`${API}/bookmarks/${id}/toggle_favorite/`, { method: 'POST' });
    favBtn.classList.toggle('on', bm.is_favorite);
    favBtn.textContent = bm.is_favorite ? '★' : '☆';
    loadStats();
  } else if (editBtn) {
    openDialog(CARDS.find(c => c.id === id));
  } else if (delBtn) {
    if (!confirm('Delete this bookmark?')) return;
    await api(`${API}/bookmarks/${id}/`, { method: 'DELETE' });
    toast('Bookmark deleted.');
    refreshAll();
  } else if (link) {
    // Count the click via the @action, then let the link open normally.
    api(`${API}/bookmarks/${id}/visit/`, { method: 'POST' }).then(loadStats).catch(() => {});
  }
});

// ── Select / bulk-delete mode ───────────────────────────────────────
const bulkBar = $('#bulkBar');
$('#selectBtn').addEventListener('click', () => {
  state.selecting = true; state.selected.clear();
  bulkBar.hidden = false; updateBulkCount(); render();
});
$('#bulkCancel').addEventListener('click', exitSelect);
function exitSelect() {
  state.selecting = false; state.selected.clear();
  bulkBar.hidden = true; render();
}
function toggleSelect(id, card) {
  if (state.selected.has(id)) state.selected.delete(id);
  else state.selected.add(id);
  card.classList.toggle('selected', state.selected.has(id));
  updateBulkCount();
}
function updateBulkCount() {
  $('#bulkCount').textContent = `${state.selected.size} selected`;
  $('#bulkDelete').disabled = state.selected.size === 0;
}
$('#bulkDelete').addEventListener('click', async () => {
  const ids = [...state.selected];
  if (!ids.length) return;
  if (!confirm(`Delete ${ids.length} bookmark${ids.length === 1 ? '' : 's'}?`)) return;
  const res = await api(`${API}/bookmarks/bulk_delete/`, { method: 'POST', body: { ids } });
  toast(`Deleted ${res.deleted} in one request.`);
  exitSelect();
  refreshAll();
});

// ── Add / edit dialog ───────────────────────────────────────────────
const overlay = $('#editOverlay'), form = $('#bookmarkForm');
let pickedTags = new Set();

function buildTagPicker() {
  const p = $('#tagPicker');
  p.innerHTML = '';
  for (const t of TAGS) {
    const el = document.createElement('span');
    el.className = 'tag-opt' + (pickedTags.has(t.id) ? ' on' : '');
    el.style.setProperty('--dot', tagColor(t.slug));
    el.textContent = t.name;
    el.onclick = () => {
      if (pickedTags.has(t.id)) pickedTags.delete(t.id);
      else pickedTags.add(t.id);
      el.classList.toggle('on');
    };
    p.appendChild(el);
  }
}

function openDialog(bm) {
  clearErrors();
  form.reset();
  pickedTags = new Set(bm ? bm.tags.map(t => t.id) : []);
  buildTagPicker();
  if (bm) {
    $('#dialogTitle').textContent = 'Edit bookmark';
    $('#methodNote').textContent = `PATCH /api/bookmarks/${bm.id}/`;
    form.id.value = bm.id;
    form.title.value = bm.title;
    form.url.value = bm.url;
    form.status.value = bm.status;
    form.is_favorite.checked = bm.is_favorite;
    form.description.value = bm.description;
  } else {
    $('#dialogTitle').textContent = 'Add bookmark';
    $('#methodNote').textContent = 'POST /api/bookmarks/';
    form.id.value = '';
  }
  overlay.hidden = false;
  setTimeout(() => form.title.focus(), 40);
}
function closeDialog() { overlay.hidden = true; }
$('#addBtn').addEventListener('click', () => openDialog(null));
$('#dialogClose').addEventListener('click', closeDialog);
$('#dialogCancel').addEventListener('click', closeDialog);
overlay.addEventListener('click', e => { if (e.target === overlay) closeDialog(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !overlay.hidden) closeDialog(); });

function clearErrors() {
  $$('.field').forEach(f => f.classList.remove('invalid'));
  $$('.err').forEach(e => (e.textContent = ''));
  $('#formError').hidden = true;
}
function paintErrors(errData) {
  if (!errData) return;
  for (const [field, msgs] of Object.entries(errData)) {
    const small = $(`[data-err="${field}"]`);
    const text = Array.isArray(msgs) ? msgs.join(' ') : String(msgs);
    if (small) {
      small.textContent = text;
      small.closest('.field').classList.add('invalid');
    } else {
      const box = $('#formError');
      box.textContent = `${field}: ${text}`;
      box.hidden = false;
    }
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  clearErrors();
  const id = form.id.value;
  const payload = {
    title: form.title.value.trim(),
    url: form.url.value.trim(),
    status: form.status.value,
    is_favorite: form.is_favorite.checked,
    description: form.description.value.trim(),
    tag_ids: [...pickedTags],
  };
  try {
    if (id) {
      await api(`${API}/bookmarks/${id}/`, { method: 'PATCH', body: payload });
      toast('Bookmark updated.');
    } else {
      await api(`${API}/bookmarks/`, { method: 'POST', body: payload });
      toast('Bookmark saved.');
    }
    closeDialog();
    refreshAll();
  } catch (err) {
    if (err.status === 400) paintErrors(err.data);
    else toast('Something went wrong.', true);
  }
});

// ── Boot ────────────────────────────────────────────────────────────
function refreshAll() { loadStats(); loadTags(); render(); }
(async function boot() {
  await loadTags();
  loadStats();
  render();
})();
