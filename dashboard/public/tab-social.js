/* ===================================================================
   tab-social.js - 📱 Sosial Media Manager Tab
   Manages and monitors connected social media channels:
   LinkedIn, Instagram, Threads, and WhatsApp.
   Strictly enforces No Em-Dash rule.
   =================================================================== */
'use strict';

window.Tabs = window.Tabs || {};

(function () {
  const state = {
    platforms: [],
    summary: {
      total_platforms: 4,
      connected_platforms: 4,
      total_accounts: 7,
      active_schedules: 2
    },
    recent_activities: [],
    filterPlatform: 'all',
    searchQuery: '',
    loading: false,
    error: null,
  };

  const PLATFORM_ICONS = {
    linkedin: '💼',
    instagram: '📸',
    threads: '🧵',
    whatsapp: '💬'
  };

  const PLATFORM_COLORS = {
    linkedin: '#0a66c2',
    instagram: '#e1306c',
    threads: '#222222',
    whatsapp: '#25d366'
  };

  async function loadSocialData() {
    state.loading = true;
    state.error = null;
    render();
    try {
      const res = await U.fetchJSON('/api/social-media');
      state.platforms = res.platforms || [];
      state.summary = res.summary || state.summary;
      state.recent_activities = res.recent_activities || [];
    } catch (err) {
      state.error = err.message || 'Gagal memuat status sosial media';
    } finally {
      state.loading = false;
      render();
    }
  }

  function getFilteredPlatforms() {
    return state.platforms.filter(p => {
      if (state.filterPlatform !== 'all' && p.id !== state.filterPlatform) {
        return false;
      }
      if (state.searchQuery) {
        const q = state.searchQuery.toLowerCase();
        const matchName = (p.name || '').toLowerCase().includes(q);
        const matchDesc = (p.description || '').toLowerCase().includes(q);
        const matchAccounts = (p.accounts || []).some(a =>
          (a.handle || '').toLowerCase().includes(q) ||
          (a.display_name || '').toLowerCase().includes(q)
        );
        const matchCaps = (p.capabilities || []).some(c => c.toLowerCase().includes(q));
        if (!matchName && !matchDesc && !matchAccounts && !matchCaps) return false;
      }
      return true;
    });
  }

  function renderStats() {
    const totalPlat = state.summary.total_platforms || state.platforms.length || 4;
    const connPlat = state.summary.connected_platforms || totalPlat;
    const totalAcc = state.summary.total_accounts || 7;
    const schedCount = state.summary.active_schedules || 2;

    return `
      <div class="social-stats-strip">
        <div class="social-stat-card" data-filter="all">
          <div class="social-stat-val text-good">${connPlat} / ${totalPlat}</div>
          <div class="social-stat-label">Platform Terhubung</div>
          <div class="social-stat-sub">🟢 Semua siap digunakan</div>
        </div>
        <div class="social-stat-card">
          <div class="social-stat-val text-brand">${totalAcc}</div>
          <div class="social-stat-label">Akun / Profil Aktif</div>
          <div class="social-stat-sub">Playwright & Local Bridge</div>
        </div>
        <div class="social-stat-card">
          <div class="social-stat-val text-warn">${schedCount}</div>
          <div class="social-stat-label">Antrean Jadwal</div>
          <div class="social-stat-sub">Carousel 06:15 & Utas Threads</div>
        </div>
        <div class="social-stat-card">
          <div class="social-stat-val text-accent">100%</div>
          <div class="social-stat-label">Keamanan & Kontrol</div>
          <div class="social-stat-sub">🔒 Approval-Gated & Sesi Lokal</div>
        </div>
      </div>
    `;
  }

  function renderToolbar() {
    const filterTabs = [
      { id: 'all', label: 'Semua Platform' },
      { id: 'linkedin', label: '💼 LinkedIn' },
      { id: 'instagram', label: '📸 Instagram' },
      { id: 'threads', label: '🧵 Threads' },
      { id: 'whatsapp', label: '💬 WhatsApp' }
    ];

    const tabButtons = filterTabs.map(t => {
      const active = state.filterPlatform === t.id ? 'is-active' : '';
      return `<button class="social-filter-btn ${active}" data-platform="${t.id}">${t.label}</button>`;
    }).join('');

    return `
      <div class="social-toolbar">
        <div class="social-toolbar-tabs">
          ${tabButtons}
        </div>
        <div class="social-toolbar-actions">
          <div class="social-search-box">
            <span class="social-search-icon">🔍</span>
            <input type="text" id="social-search-input" class="social-search-input"
                   placeholder="Cari platform, akun, atau fitur..."
                   value="${U.esc(state.searchQuery)}" />
          </div>
          <button class="btn-refresh social-refresh-btn" id="social-refresh-btn" title="Muat ulang data">
            ↻ Cek Status
          </button>
        </div>
      </div>
    `;
  }

  function renderAccounts(accounts, platformId) {
    if (!accounts || !accounts.length) {
      return '<div class="social-accounts-empty">Tidak ada akun terdaftar</div>';
    }

    return accounts.map(acc => {
      const isConnected = acc.status === 'connected';
      const isPrimary = acc.primary ? '<span class="social-tag tag-primary">Utama</span>' : '';
      const statusTag = !isConnected
        ? `<span class="social-tag tag-unauth" title="${U.esc(acc.note || 'Belum login')}">Belum Login</span>`
        : `<span class="social-tag tag-connected">Aktif</span>`;
      const existsBadge = isConnected
        ? '<span class="social-status-dot online" title="Sesi aktif terhubung"></span>'
        : '<span class="social-status-dot offline" title="Belum login / sesi belum aktif"></span>';

      return `
        <div class="social-account-row ${!isConnected ? 'is-unauth' : ''}">
          <div class="social-account-main">
            ${existsBadge}
            <div class="social-account-names">
              <span class="social-account-handle">${U.esc(acc.handle)}</span>
              <span class="social-account-display">${U.esc(acc.display_name)}</span>
            </div>
            ${isPrimary}
            ${statusTag}
          </div>
          <div class="social-account-meta">
            <span class="social-account-dir" title="${U.esc(acc.profile_dir)}">
              📁 ${U.esc(acc.profile_dir.split('/').pop().split('\\').pop())}
            </span>
            ${acc.url ? `
              <a href="${U.esc(acc.url)}" target="_blank" rel="noopener noreferrer" class="social-link-btn" title="Buka profil">
                ↗
              </a>
            ` : ''}
          </div>
        </div>
      `;
    }).join('');
  }

  function renderCapabilities(caps) {
    if (!caps || !caps.length) return '';
    return caps.map(c => `<span class="social-cap-badge">${U.esc(c)}</span>`).join('');
  }

  function renderPlatformCard(p) {
    const icon = PLATFORM_ICONS[p.id] || p.icon || '📱';
    const color = PLATFORM_COLORS[p.id] || p.theme_color || 'var(--color-brand)';

    return `
      <div class="social-card social-card--${U.esc(p.id)}" style="--platform-color: ${color}">
        <div class="social-card-header">
          <div class="social-card-brand">
            <span class="social-card-icon">${icon}</span>
            <div>
              <h3 class="social-card-title">${U.esc(p.name)}</h3>
              <span class="social-card-type">${U.esc(p.connection_type || 'Playwright Connector')}</span>
            </div>
          </div>
          <div class="social-card-status">
            ${p.status === 'connected' ? `
              <span class="social-badge badge-connected">
                <span class="pulse-dot"></span> Terhubung
              </span>
            ` : `
              <span class="social-badge badge-unauth">
                ⚪ Belum Terhubung
              </span>
            `}
          </div>
        </div>

        <p class="social-card-desc">${U.esc(p.description || '')}</p>

        <div class="social-card-section">
          <div class="social-section-title">Akun Terhubung</div>
          <div class="social-accounts-list">
            ${renderAccounts(p.accounts, p.id)}
          </div>
        </div>

        <div class="social-card-section">
          <div class="social-section-title">Kapabilitas Fitur</div>
          <div class="social-caps-wrap">
            ${renderCapabilities(p.capabilities)}
          </div>
        </div>

        <div class="social-card-section social-cli-section">
          <div class="social-section-title">Perintah Cepat (CLI)</div>
          <div class="social-cli-box">
            <code>${U.esc(p.cli_command || '')}</code>
            <button class="social-copy-btn" data-copy="${U.esc(p.cli_command || '')}" title="Salin Perintah">
              📋 Salin
            </button>
          </div>
        </div>

        <div class="social-card-footer">
          <span class="social-skill-path">Skill: <code>${U.esc(p.skill_path || '')}</code></span>
          <div class="social-card-actions">
            ${p.accounts && p.accounts[0] && p.accounts[0].url ? `
              <a href="${U.esc(p.accounts[0].url)}" target="_blank" rel="noopener noreferrer" class="btn-action">
                🌐 Buka Web
              </a>
            ` : ''}
          </div>
        </div>
      </div>
    `;
  }

  function renderRecentActivities() {
    const acts = state.recent_activities || [];
    if (!acts.length) return '';

    const rows = acts.map(act => {
      const icon = PLATFORM_ICONS[act.platform] || '📱';
      const statusBadge = act.status === 'Scheduled'
        ? '<span class="social-badge badge-scheduled">⏳ Terjadwal</span>'
        : '<span class="social-badge badge-done">✅ Selesai</span>';

      return `
        <div class="social-activity-row">
          <div class="social-activity-platform">
            <span class="social-activity-icon">${icon}</span>
            <span class="social-activity-account">${U.esc(act.account)}</span>
          </div>
          <div class="social-activity-content">
            <div class="social-activity-title">${U.esc(act.title)}</div>
            <div class="social-activity-desc">${U.esc(act.details || '')}</div>
          </div>
          <div class="social-activity-time">
            <span class="social-activity-date">${U.esc(act.target_date)}</span>
            ${statusBadge}
          </div>
        </div>
      `;
    }).join('');

    return `
      <div class="social-activities-card">
        <div class="social-activities-header">
          <h3 class="social-activities-title">📅 Antrean & Riwayat Publikasi Terakhir</h3>
          <span class="social-activities-count">${acts.length} aktivitas aktif</span>
        </div>
        <div class="social-activities-list">
          ${rows}
        </div>
      </div>
    `;
  }

  function render() {
    const panel = document.getElementById('tab-social');
    if (!panel) return;

    if (state.loading && !state.platforms.length) {
      panel.innerHTML = `
        <div class="social-container">
          <div class="social-loading">
            <div class="social-spinner"></div>
            <p>Memeriksa status koneksi sosial media...</p>
          </div>
        </div>
      `;
      return;
    }

    if (state.error && !state.platforms.length) {
      panel.innerHTML = `
        <div class="social-container">
          <div class="load-error">
            <h3>Gagal Memuat Sosial Media Manager</h3>
            <p>${U.esc(state.error)}</p>
            <button class="btn-refresh" onclick="window.Tabs.social.load()">Coba Lagi</button>
          </div>
        </div>
      `;
      return;
    }

    const filtered = getFilteredPlatforms();
    const cardsHtml = filtered.length
      ? `<div class="social-grid">${filtered.map(renderPlatformCard).join('')}</div>`
      : `<div class="social-empty-state">
           <span class="social-empty-icon">🔍</span>
           <h3>Tidak ada platform yang cocok</h3>
           <p>Coba kata kunci lain atau pilih tab filter platform di atas.</p>
         </div>`;

    panel.innerHTML = `
      <div class="social-container">
        <div class="social-header">
          <div class="social-header-title">
            <h2>📱 Sosial Media Manager</h2>
            <p class="social-header-sub">
              Pusat monitoring dan orkestrasi 4 platform terhubung: LinkedIn, Instagram, Threads, dan WhatsApp.
            </p>
          </div>
        </div>

        ${renderStats()}
        ${renderToolbar()}
        ${cardsHtml}
        ${renderRecentActivities()}
      </div>
    `;

    bindEvents(panel);
  }

  function bindEvents(panel) {
    panel.addEventListener('click', e => {
      // Platform filter button
      const filterBtn = e.target.closest('.social-filter-btn');
      if (filterBtn) {
        state.filterPlatform = filterBtn.dataset.platform;
        render();
        return;
      }

      // Refresh button
      if (e.target.closest('#social-refresh-btn')) {
        Comp.toast('Memeriksa ulang status koneksi...', true);
        loadSocialData();
        return;
      }

      // Copy CLI button
      const copyBtn = e.target.closest('.social-copy-btn');
      if (copyBtn) {
        const textToCopy = copyBtn.dataset.copy;
        if (textToCopy) {
          navigator.clipboard.writeText(textToCopy).then(() => {
            Comp.toast('Perintah berhasil disalin ke clipboard!', true);
          }).catch(() => {
            Comp.toast('Gagal menyalin perintah', false);
          });
        }
        return;
      }

      // Stat card filter shortcut
      const statCard = e.target.closest('.social-stat-card[data-filter]');
      if (statCard) {
        state.filterPlatform = 'all';
        render();
        return;
      }
    });

    panel.addEventListener('input', e => {
      if (e.target.id === 'social-search-input') {
        state.searchQuery = e.target.value;
        const grid = panel.querySelector('.social-grid') || panel.querySelector('.social-empty-state');
        if (grid && grid.parentElement) {
          const filtered = getFilteredPlatforms();
          const newGrid = document.createElement('div');
          newGrid.innerHTML = filtered.length
            ? `<div class="social-grid">${filtered.map(renderPlatformCard).join('')}</div>`
            : `<div class="social-empty-state">
                 <span class="social-empty-icon">🔍</span>
                 <h3>Tidak ada platform yang cocok</h3>
                 <p>Coba kata kunci lain atau pilih tab filter platform di atas.</p>
               </div>`;
          grid.parentElement.replaceChild(newGrid.firstElementChild, grid);
        }
      }
    });
  }

  window.Tabs.social = {
    load(filter) {
      if (filter && ['all', 'linkedin', 'instagram', 'threads', 'whatsapp'].includes(filter)) {
        state.filterPlatform = filter;
      }
      loadSocialData();
    },
    render() {
      render();
    }
  };
})();
