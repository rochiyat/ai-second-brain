/* ===================================================================
   tab-ideas.js - 💡 Ide Tab (Ideas & Innovation Backlog)
   Manage product ideas, research initiatives, and feature proposals.
   Allows exploring, status tracking, editing, and promoting ideas to tickets.
   Strictly enforces No Em-Dash rule.
   =================================================================== */
'use strict';

window.Tabs = window.Tabs || {};

(function () {
  const state = {
    items: [],
    counts: { total: 0, draft: 0, exploring: 0, ready: 0, backlog: 0, done: 0 },
    projects: [],
    last_updated: '',
    filterStatus: 'all',
    filterProject: 'all',
    searchQuery: '',
    showForm: false,
    editingId: null,
    loading: false,
    error: null,
  };

  const STATUS_CONFIG = {
    draft: { label: '💡 Draft', badge: 'muted' },
    exploring: { label: '🔍 Exploring', badge: 'warn' },
    ready: { label: '📐 Ready for PRD', badge: 'good' },
    backlog: { label: '⏳ Backlog', badge: 'muted' },
    done: { label: '✅ Converted', badge: 'good' },
  };

  function projCat(project) {
    if (window.projCat) return window.projCat(project);
    const p = (project || '').toLowerCase();
    if (p.includes('lms') || p.includes('bithealth')) return 'cat-lms';
    if (p.includes('amor') || p.includes('bakery')) return 'cat-amor';
    if (p.includes('sit') || p.includes('widya') || p.includes('cendekia') || p.includes('wicend')) return 'cat-sit';
    return 'cat-1';
  }

  function impactBadge(impact) {
    const imp = (impact || 'medium').toLowerCase();
    if (imp === 'high') return Comp.badge('serious', '🔥 High Impact');
    if (imp === 'low') return Comp.badge('muted', '🌱 Low Impact');
    return Comp.badge('warn', '⚡ Med Impact');
  }

  function effortBadge(effort) {
    const eff = (effort || 'medium').toLowerCase();
    if (eff === 'large') return Comp.badge('serious', '🐘 Large Effort');
    if (eff === 'small') return Comp.badge('good', '⚡ Quick Win');
    return Comp.badge('muted', '⚖️ Med Effort');
  }

  function fmtDate(isoStr) {
    if (!isoStr) return '-';
    try {
      const d = new Date(isoStr);
      return d.toLocaleDateString('id-ID', {
        day: 'numeric',
        month: 'short',
        year: 'numeric'
      });
    } catch {
      return isoStr.slice(0, 10);
    }
  }

  async function loadIdeas() {
    state.loading = true;
    state.error = null;
    try {
      const res = await U.fetchJSON('/api/ideas');
      state.items = res.items || [];
      state.counts = res.counts || { total: 0, draft: 0, exploring: 0, ready: 0, backlog: 0, done: 0 };
      state.projects = res.projects || [];
      state.last_updated = res.last_updated || '';
    } catch (err) {
      state.error = err.message || 'Gagal memuat daftar ide';
    } finally {
      state.loading = false;
      render();
    }
  }

  function getFilteredItems() {
    return state.items.filter(item => {
      // Status filter
      if (state.filterStatus !== 'all' && item.status !== state.filterStatus) {
        return false;
      }
      // Project filter
      if (state.filterProject !== 'all' && item.project !== state.filterProject) {
        return false;
      }
      // Search query
      if (state.searchQuery) {
        const q = state.searchQuery.toLowerCase();
        const t = (item.title || '').toLowerCase();
        const d = (item.description || '').toLowerCase();
        const n = (item.notes || '').toLowerCase();
        const c = (item.category || '').toLowerCase();
        const p = (item.project || '').toLowerCase();
        const id = (item.id || '').toLowerCase();
        if (!t.includes(q) && !d.includes(q) && !n.includes(q) && !c.includes(q) && !p.includes(q) && !id.includes(q)) {
          return false;
        }
      }
      return true;
    });
  }

  function renderStatsStrip() {
    const c = state.counts;
    const cards = [
      { key: 'all', label: 'Total Ide', val: c.total || 0, icon: '💡' },
      { key: 'draft', label: 'Draft', val: c.draft || 0, icon: '📝' },
      { key: 'exploring', label: 'Exploring', val: c.exploring || 0, icon: '🔍' },
      { key: 'ready', label: 'Ready PRD', val: c.ready || 0, icon: '📐' },
      { key: 'backlog', label: 'Backlog', val: c.backlog || 0, icon: '⏳' },
      { key: 'done', label: 'Converted', val: c.done || 0, icon: '✅' },
    ];

    return `
      <div class="ideas-stats-strip">
        ${cards.map(it => `
          <div class="ideas-stat-card ${state.filterStatus === it.key ? 'is-active' : ''}" data-status-filter="${it.key}">
            <div class="ideas-stat-label">
              <span>${it.icon}</span>
              <span>${it.label}</span>
            </div>
            <div class="ideas-stat-val">${it.val}</div>
          </div>
        `).join('')}
      </div>
    `;
  }

  function renderToolbar() {
    return `
      <div class="ideas-toolbar">
        <div class="ideas-toolbar-left">
          <div class="ideas-search-box">
            <span class="ideas-search-icon">🔍</span>
            <input
              type="text"
              class="ideas-search-input"
              id="ideas-search-input"
              placeholder="Cari ide, kata kunci, kategori..."
              value="${U.esc(state.searchQuery)}"
            />
          </div>

          <select class="ideas-select-filter" id="ideas-filter-project">
            <option value="all">📁 Semua Project</option>
            ${state.projects.map(p => `
              <option value="${U.esc(p)}" ${state.filterProject === p ? 'selected' : ''}>${U.esc(p)}</option>
            `).join('')}
          </select>

          <select class="ideas-select-filter" id="ideas-filter-status">
            <option value="all" ${state.filterStatus === 'all' ? 'selected' : ''}>🎯 Semua Status</option>
            <option value="draft" ${state.filterStatus === 'draft' ? 'selected' : ''}>💡 Draft</option>
            <option value="exploring" ${state.filterStatus === 'exploring' ? 'selected' : ''}>🔍 Exploring</option>
            <option value="ready" ${state.filterStatus === 'ready' ? 'selected' : ''}>📐 Ready for PRD</option>
            <option value="backlog" ${state.filterStatus === 'backlog' ? 'selected' : ''}>⏳ Backlog</option>
            <option value="done" ${state.filterStatus === 'done' ? 'selected' : ''}>✅ Converted</option>
          </select>
        </div>

        <div class="ideas-toolbar-right">
          <button class="ideas-btn-primary" id="btn-toggle-idea-form">
            <span>➕</span>
            <span>Tambah Ide Baru</span>
          </button>
        </div>
      </div>
    `;
  }

  function renderForm() {
    if (!state.showForm && !state.editingId) return '';

    const editingItem = state.editingId ? state.items.find(it => it.id === state.editingId) : null;
    const isEdit = Boolean(editingItem);

    const title = isEdit ? editingItem.title : '';
    const project = isEdit ? editingItem.project : (state.projects[0] || 'LMS Bithealth');
    const category = isEdit ? editingItem.category : '';
    const status = isEdit ? editingItem.status : 'draft';
    const impact = isEdit ? editingItem.impact : 'Medium';
    const effort = isEdit ? editingItem.effort : 'Medium';
    const description = isEdit ? editingItem.description : '';
    const notes = isEdit ? editingItem.notes : '';

    return `
      <div class="ideas-form-container">
        <h3 class="ideas-form-title">
          <span>${isEdit ? '✏️ Edit Ide' : '💡 Tambah Ide Baru'}</span>
        </h3>

        <form id="ideas-input-form" onsubmit="return false;">
          <div class="ideas-form-grid">
            <div class="ideas-form-group span-full">
              <label class="ideas-form-label">Judul Ide / Inisiatif *</label>
              <input
                type="text"
                class="ideas-form-input"
                id="form-idea-title"
                placeholder="Contoh: Modul Registrasi Calon Siswa Inden"
                value="${U.esc(title)}"
                required
              />
            </div>

            <div class="ideas-form-group">
              <label class="ideas-form-label">Project</label>
              <input
                type="text"
                class="ideas-form-input"
                id="form-idea-project"
                list="idea-projects-list"
                placeholder="Pilih atau ketik nama project"
                value="${U.esc(project)}"
              />
              <datalist id="idea-projects-list">
                ${state.projects.map(p => `<option value="${U.esc(p)}"></option>`).join('')}
                <option value="LMS Bithealth"></option>
                <option value="ERP WICEND"></option>
                <option value="Amor Bakery"></option>
                <option value="LEARNING IQROLIFE"></option>
                <option value="SI KSS"></option>
                <option value="General"></option>
              </datalist>
            </div>

            <div class="ideas-form-group">
              <label class="ideas-form-label">Kategori</label>
              <input
                type="text"
                class="ideas-form-input"
                id="form-idea-category"
                placeholder="Contoh: RBAC Architecture, SPMB, UI/UX"
                value="${U.esc(category)}"
              />
            </div>

            <div class="ideas-form-group">
              <label class="ideas-form-label">Status Awal</label>
              <select class="ideas-form-select" id="form-idea-status">
                <option value="draft" ${status === 'draft' ? 'selected' : ''}>💡 Draft</option>
                <option value="exploring" ${status === 'exploring' ? 'selected' : ''}>🔍 Exploring</option>
                <option value="ready" ${status === 'ready' ? 'selected' : ''}>📐 Ready for PRD</option>
                <option value="backlog" ${status === 'backlog' ? 'selected' : ''}>⏳ Backlog</option>
                <option value="done" ${status === 'done' ? 'selected' : ''}>✅ Converted</option>
              </select>
            </div>

            <div class="ideas-form-group">
              <label class="ideas-form-label">Impact</label>
              <select class="ideas-form-select" id="form-idea-impact">
                <option value="High" ${impact === 'High' ? 'selected' : ''}>🔥 High Impact</option>
                <option value="Medium" ${impact === 'Medium' ? 'selected' : ''}>⚡ Medium Impact</option>
                <option value="Low" ${impact === 'Low' ? 'selected' : ''}>🌱 Low Impact</option>
              </select>
            </div>

            <div class="ideas-form-group">
              <label class="ideas-form-label">Effort / Kompleksitas</label>
              <select class="ideas-form-select" id="form-idea-effort">
                <option value="Small" ${effort === 'Small' ? 'selected' : ''}>⚡ Small (Quick Win)</option>
                <option value="Medium" ${effort === 'Medium' ? 'selected' : ''}>⚖️ Medium</option>
                <option value="Large" ${effort === 'Large' ? 'selected' : ''}>🐘 Large (Architecture / Cross-team)</option>
              </select>
            </div>

            <div class="ideas-form-group span-full">
              <label class="ideas-form-label">Deskripsi Ide / Problem Statement</label>
              <textarea
                class="ideas-form-textarea"
                id="form-idea-desc"
                placeholder="Jelaskan masalah yang ingin diselesaikan, konteks kebutuhan, atau mekanisme fitur..."
              >${U.esc(description)}</textarea>
            </div>

            <div class="ideas-form-group span-full">
              <label class="ideas-form-label">Catatan / Referensi Diskusi / Action Item</label>
              <textarea
                class="ideas-form-textarea"
                id="form-idea-notes"
                placeholder="Contoh: Dibahas pada meeting 14 Sept bersama Pak Irfan, target riset minggu depan..."
              >${U.esc(notes)}</textarea>
            </div>
          </div>

          <div class="ideas-form-actions">
            <button type="button" class="ideas-btn-cancel" id="btn-cancel-idea-form">Batal</button>
            <button type="submit" class="ideas-btn-primary" id="btn-save-idea">
              <span>💾</span>
              <span>${isEdit ? 'Perbarui Ide' : 'Simpan Ide'}</span>
            </button>
          </div>
        </form>
      </div>
    `;
  }

  function renderCard(item) {
    const statusCfg = STATUS_CONFIG[item.status] || { label: item.status, badge: 'muted' };
    const dateFormatted = fmtDate(item.created_at);

    return `
      <div class="idea-card" data-idea-id="${U.esc(item.id)}">
        <div class="idea-card-header">
          <div class="idea-card-badges-left">
            <span class="idea-id-badge">${U.esc(item.id)}</span>
            ${Comp.badge(projCat(item.project), item.project || 'Other')}
            ${item.category ? Comp.badge('muted', item.category) : ''}
          </div>
          <div class="idea-card-badges-right">
            ${impactBadge(item.impact)}
            ${effortBadge(item.effort)}
          </div>
        </div>

        <h4 class="idea-card-title">${U.esc(item.title)}</h4>

        ${item.description ? `<p class="idea-card-desc">${U.esc(item.description)}</p>` : ''}

        ${item.notes ? `
          <div class="idea-card-notes">
            <span>💬 ${U.esc(item.notes)}</span>
          </div>
        ` : ''}

        <div class="idea-card-footer">
          <div class="idea-card-meta">
            <span>Dibuat: ${dateFormatted}</span>
          </div>

          <div class="idea-card-actions">
            <select class="idea-status-select" data-update-status="${U.esc(item.id)}" title="Ubah status ide">
              <option value="draft" ${item.status === 'draft' ? 'selected' : ''}>💡 Draft</option>
              <option value="exploring" ${item.status === 'exploring' ? 'selected' : ''}>🔍 Exploring</option>
              <option value="ready" ${item.status === 'ready' ? 'selected' : ''}>📐 Ready</option>
              <option value="backlog" ${item.status === 'backlog' ? 'selected' : ''}>⏳ Backlog</option>
              <option value="done" ${item.status === 'done' ? 'selected' : ''}>✅ Converted</option>
            </select>

            ${item.status !== 'done' ? `
              <button class="idea-btn-promote" data-promote-id="${U.esc(item.id)}" title="Ubah ide ini menjadi ticket kerja di tab Work">
                <span>🚀</span>
                <span>Jadikan Ticket</span>
              </button>
            ` : ''}

            <button class="cal-btn-edit" data-edit-id="${U.esc(item.id)}" title="Edit detail ide">
              ✏️
            </button>

            <button class="idea-btn-delete" data-delete-id="${U.esc(item.id)}" title="Hapus ide">
              🗑️
            </button>
          </div>
        </div>
      </div>
    `;
  }

  function renderGrid(filteredItems) {
    if (filteredItems.length === 0) {
      return `
        <div class="ideas-empty-state">
          <div class="ideas-empty-icon">💡</div>
          <div class="ideas-empty-text">Tidak ada ide yang cocok</div>
          <div class="ideas-empty-sub">Coba ubah filter atau kata kunci pencarian, atau tambahkan ide baru.</div>
        </div>
      `;
    }

    return `
      <div class="ideas-grid">
        ${filteredItems.map(renderCard).join('')}
      </div>
    `;
  }

  function render() {
    const container = document.getElementById('tab-ideas');
    if (!container) return;

    if (state.loading && state.items.length === 0) {
      container.innerHTML = `
        <div class="ideas-container">
          <div class="ideas-empty-state">
            <div class="ideas-empty-icon">⏳</div>
            <div class="ideas-empty-text">Memuat backlog ide...</div>
          </div>
        </div>
      `;
      return;
    }

    if (state.error && state.items.length === 0) {
      container.innerHTML = `
        <div class="ideas-container">
          <div class="ideas-empty-state">
            <div class="ideas-empty-icon">⚠️</div>
            <div class="ideas-empty-text">Gagal Memuat Data</div>
            <div class="ideas-empty-sub">${U.esc(state.error)}</div>
            <button class="ideas-btn-primary" style="margin: 16px auto 0;" id="btn-retry-ideas">Coba Lagi</button>
          </div>
        </div>
      `;
      return;
    }

    const filteredItems = getFilteredItems();

    container.innerHTML = `
      <div class="ideas-container">
        ${renderStatsStrip()}
        ${renderToolbar()}
        ${renderForm()}
        ${renderGrid(filteredItems)}
      </div>
    `;
  }

  /* ── Event Listeners ─────────────────────────────────────────── */
  const panel = document.getElementById('tab-ideas');
  if (panel) {
    panel.addEventListener('click', async (e) => {
      if (e.target.closest('#btn-retry-ideas')) {
        loadIdeas();
        return;
      }

      const statCard = e.target.closest('.ideas-stat-card');
      if (statCard) {
        const filter = statCard.dataset.statusFilter;
        state.filterStatus = filter;
        render();
        return;
      }

      if (e.target.closest('#btn-toggle-idea-form')) {
        state.showForm = !state.showForm;
        state.editingId = null;
        render();
        return;
      }

      if (e.target.closest('#btn-cancel-idea-form')) {
        state.showForm = false;
        state.editingId = null;
        render();
        return;
      }

      const editBtn = e.target.closest('[data-edit-id]');
      if (editBtn) {
        state.editingId = editBtn.dataset.editId;
        state.showForm = true;
        render();
        const formEl = document.getElementById('ideas-input-form');
        if (formEl) formEl.scrollIntoView({ behavior: 'smooth' });
        return;
      }

      const deleteBtn = e.target.closest('[data-delete-id]');
      if (deleteBtn) {
        const id = deleteBtn.dataset.deleteId;
        if (confirm(`Yakin ingin menghapus ide ${id}?`)) {
          try {
            await U.fetchJSON('/api/ideas', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ action: 'delete', id }),
            });
            Comp.toast(`Ide ${id} berhasil dihapus`, true);
            loadIdeas();
          } catch (err) {
            Comp.toast(`Gagal menghapus: ${err.message}`, false);
          }
        }
        return;
      }

      const promoteBtn = e.target.closest('[data-promote-id]');
      if (promoteBtn) {
        const id = promoteBtn.dataset.promoteId;
        const item = state.items.find(it => it.id === id);
        if (!item) return;

        promoteBtn.disabled = true;
        promoteBtn.textContent = 'Mempromosikan...';

        try {
          let priority = 'P1';
          if (item.impact === 'High') priority = 'P0';
          else if (item.impact === 'Low') priority = 'P2';

          const note = [
            item.description || '',
            item.notes ? `Catatan: ${item.notes}` : '',
            `[Dipromosikan dari Ide ${item.id}]`
          ].filter(Boolean).join('\n\n');

          const res = await U.fetchJSON('/api/action', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              title: item.title,
              project: item.project || 'Other',
              priority: priority,
              note: note,
            }),
          });

          const ticketId = (res.ticket && res.ticket.id) || 'TICK';

          await U.fetchJSON('/api/ideas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              action: 'update',
              id: item.id,
              status: 'done',
              notes: (item.notes ? item.notes + ' - ' : '') + `Telah dipromosikan ke ticket ${ticketId}`
            }),
          });

          Comp.toast(`🚀 Sukses! Ide ${item.id} dijadikan ticket ${ticketId}`, true);
          window.dispatchEvent(new CustomEvent('psb:ticket-saved', { detail: { id: ticketId } }));
          loadIdeas();
        } catch (err) {
          Comp.toast(`Gagal mempromosikan ide: ${err.message}`, false);
          promoteBtn.disabled = false;
          promoteBtn.innerHTML = '<span>🚀</span><span>Jadikan Ticket</span>';
        }
        return;
      }
    });

    panel.addEventListener('submit', async (e) => {
      if (e.target.id !== 'ideas-input-form') return;
      e.preventDefault();

      const title = (document.getElementById('form-idea-title')?.value || '').trim();
      if (!title) {
        Comp.toast('Judul ide tidak boleh kosong', false);
        return;
      }

      const project = (document.getElementById('form-idea-project')?.value || '').trim() || 'General';
      const category = (document.getElementById('form-idea-category')?.value || '').trim() || 'General';
      const status = document.getElementById('form-idea-status')?.value || 'draft';
      const impact = document.getElementById('form-idea-impact')?.value || 'Medium';
      const effort = document.getElementById('form-idea-effort')?.value || 'Medium';
      const description = (document.getElementById('form-idea-desc')?.value || '').trim();
      const notes = (document.getElementById('form-idea-notes')?.value || '').trim();

      const submitBtn = document.getElementById('btn-save-idea');
      if (submitBtn) submitBtn.disabled = true;

      try {
        if (state.editingId) {
          await U.fetchJSON('/api/ideas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              action: 'update',
              id: state.editingId,
              title,
              project,
              category,
              status,
              impact,
              effort,
              description,
              notes,
            }),
          });
          Comp.toast(`Ide ${state.editingId} berhasil diperbarui`, true);
        } else {
          const res = await U.fetchJSON('/api/ideas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              action: 'create',
              title,
              project,
              category,
              status,
              impact,
              effort,
              description,
              notes,
            }),
          });
          Comp.toast(`Ide ${res.idea ? res.idea.id : 'baru'} berhasil ditambahkan`, true);
        }

        state.showForm = false;
        state.editingId = null;
        loadIdeas();
      } catch (err) {
        Comp.toast(`Gagal menyimpan: ${err.message}`, false);
        if (submitBtn) submitBtn.disabled = false;
      }
    });

    panel.addEventListener('change', async (e) => {
      if (e.target.id === 'ideas-filter-project') {
        state.filterProject = e.target.value;
        render();
        return;
      }

      if (e.target.id === 'ideas-filter-status') {
        state.filterStatus = e.target.value;
        render();
        return;
      }

      const statusSelect = e.target.closest('[data-update-status]');
      if (statusSelect) {
        const id = statusSelect.dataset.updateStatus;
        const newStatus = statusSelect.value;
        try {
          await U.fetchJSON('/api/ideas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              action: 'update',
              id,
              status: newStatus,
            }),
          });
          Comp.toast(`Status ${id} diubah ke ${newStatus}`, true);
          loadIdeas();
        } catch (err) {
          Comp.toast(`Gagal update status: ${err.message}`, false);
        }
        return;
      }
    });

    panel.addEventListener('input', (e) => {
      if (e.target.id === 'ideas-search-input') {
        state.searchQuery = e.target.value;
        const container = panel.querySelector('.ideas-grid, .ideas-empty-state');
        if (container) {
          const filtered = getFilteredItems();
          const parent = container.parentElement;
          if (parent) {
            const oldGrid = parent.querySelector('.ideas-grid') || parent.querySelector('.ideas-empty-state');
            if (oldGrid) {
              const temp = document.createElement('div');
              temp.innerHTML = renderGrid(filtered);
              const newGrid = temp.firstElementChild;
              parent.replaceChild(newGrid, oldGrid);
            }
          }
        }
      }
    });
  }

  window.Tabs.ideas = {
    load(filter) {
      if (filter && ['draft', 'exploring', 'ready', 'backlog', 'done'].includes(filter)) {
        state.filterStatus = filter;
      }
      loadIdeas();
    },
    render() {
      render();
    }
  };
})();
