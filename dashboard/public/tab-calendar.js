/* ===================================================================
   tab-calendar.js - Calendar Tab: Task View Harian, Pekanan, Bulanan
   Differentiated by project (LMS, AMOR, ERP WICEND, IQROLIFE, KSS) and priority (P0, P1, P2)
   with filtering, date navigation, and ticket editor integration.
   =================================================================== */
'use strict';

window.Tabs = window.Tabs || {};

(function () {
  const MONTH_NAMES = [
    'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
  ];

  const DAY_NAMES = [
    'Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'
  ];

  const DAY_SHORT = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];

  const state = {
    view: 'week', // 'month' | 'week' | 'day'
    cursorDate: new Date(),
    todayDateStr: '',
    tickets: [],
    events: [],
    loading: false,
    error: null,
    filterProject: 'all',
    filterPriority: 'all',
    filterStatus: 'all',
  };

  function pad2(n) {
    return String(n).padStart(2, '0');
  }

  function toDateStr(d) {
    return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
  }

  function parseDate(s) {
    if (!s) return null;
    const parts = s.split('-');
    if (parts.length < 3) return null;
    return new Date(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10));
  }

  function getMondayOfWeek(d) {
    const date = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    const day = date.getDay();
    const diff = date.getDate() - day + (day === 0 ? -6 : 1);
    return new Date(date.setDate(diff));
  }

  function projectColorClass(proj) {
    const p = (proj || '').toLowerCase();
    if (p.includes('lms') || p.includes('bithealth')) return 'proj-lms';
    if (p.includes('amor') || p.includes('bakery')) return 'proj-amor';
    if (p.includes('sit') || p.includes('widya') || p.includes('cendekia') || p.includes('wicend')) return 'proj-sit';
    if (p.includes('iqro') || p.includes('iqrolife')) return 'proj-iqro';
    if (p.includes('kss')) return 'proj-kss';
    return 'proj-default';
  }

  function priorityBadgeHtml(prio) {
    const p = (prio || 'P2').toUpperCase();
    if (p === 'P0') return '<span class="badge badge--p0"><span class="prio-indicator p0"></span>P0</span>';
    if (p === 'P1') return '<span class="badge badge--p1"><span class="prio-indicator p1"></span>P1</span>';
    return '<span class="badge badge--p2"><span class="prio-indicator p2"></span>P2</span>';
  }

  function statusBadgeHtml(status) {
    const s = (status || 'todo').toLowerCase();
    if (s === 'done') return '<span class="badge badge--good">✓ Selesai</span>';
    if (s === 'in_progress') return '<span class="badge badge--warn">⚡ In Progress</span>';
    if (s === 'blocked') return '<span class="badge badge--critical">⛔ Blocked</span>';
    if (s === 'waiting') return '<span class="badge badge--serious">⏳ Waiting</span>';
    return '<span class="badge badge--muted">📋 Todo</span>';
  }

  function matchesFilters(t) {
    if (state.filterProject !== 'all') {
      const p = (t.project || '').toLowerCase();
      const target = state.filterProject.toLowerCase();
      if (target.includes('wicend') || target.includes('widya') || target.includes('sit')) {
        if (!p.includes('wicend') && !p.includes('widya') && !p.includes('sit')) return false;
      } else if (!p.includes(target) && !target.includes(p)) {
        return false;
      }
    }
    if (state.filterPriority !== 'all') {
      if ((t.priority || 'P2').toUpperCase() !== state.filterPriority) return false;
    }
    if (state.filterStatus === 'open') {
      if (t.status === 'done') return false;
    } else if (state.filterStatus === 'done') {
      if (t.status !== 'done') return false;
    }
    return true;
  }

  function getTicketsForDate(dateStr) {
    return state.tickets.filter(t => {
      if (!matchesFilters(t)) return false;
      const due = t.due || '';
      const start = t.start_date || '';
      if (due === dateStr) return true;
      if (start && due && dateStr >= start && dateStr <= due) return true;
      return false;
    });
  }

  function getEventsForDate(dateStr) {
    return state.events.filter(e => {
      if (e.date === dateStr) return true;
      if (e.start && e.start.startsWith(dateStr)) return true;
      return false;
    });
  }

  function renderHeaderHtml() {
    let periodLabel = '';
    const cur = state.cursorDate;

    if (state.view === 'month') {
      periodLabel = `${MONTH_NAMES[cur.getMonth()]} ${cur.getFullYear()}`;
    } else if (state.view === 'week') {
      const mon = getMondayOfWeek(cur);
      const sun = new Date(mon);
      sun.setDate(mon.getDate() + 6);
      if (mon.getMonth() === sun.getMonth()) {
        periodLabel = `${mon.getDate()} - ${sun.getDate()} ${MONTH_NAMES[mon.getMonth()]} ${mon.getFullYear()}`;
      } else {
        periodLabel = `${mon.getDate()} ${MONTH_NAMES[mon.getMonth()]} - ${sun.getDate()} ${MONTH_NAMES[sun.getMonth()]} ${sun.getFullYear()}`;
      }
    } else {
      periodLabel = `${DAY_NAMES[cur.getDay()]}, ${cur.getDate()} ${MONTH_NAMES[cur.getMonth()]} ${cur.getFullYear()}`;
    }

    return `
      <div class="card cal-header-card">
        <div class="cal-top-bar">
          <div class="cal-nav-group">
            <button class="cal-btn" data-cal-action="prev" title="Periode Sebelumnya">‹ Prev</button>
            <button class="cal-btn ${toDateStr(cur) === state.todayDateStr ? 'is-today-active' : ''}" data-cal-action="today">Hari Ini</button>
            <button class="cal-btn" data-cal-action="next" title="Periode Berikutnya">Next ›</button>
            <h2 class="cal-period-title">${U.esc(periodLabel)}</h2>
          </div>

          <div class="cal-view-group">
            <button class="cal-view-btn ${state.view === 'month' ? 'is-active' : ''}" data-cal-view="month">📅 Bulanan</button>
            <button class="cal-view-btn ${state.view === 'week' ? 'is-active' : ''}" data-cal-view="week">📆 Pekanan</button>
            <button class="cal-view-btn ${state.view === 'day' ? 'is-active' : ''}" data-cal-view="day">📋 Harian</button>
          </div>
        </div>

        <div class="cal-filter-bar">
          <div class="cal-filter-section">
            <span class="cal-filter-label">Project:</span>
            <div class="cal-chips">
              <button class="cal-chip ${state.filterProject === 'all' ? 'is-active' : ''}" data-cal-fproj="all">Semua</button>
              <button class="cal-chip chip--lms ${state.filterProject === 'LMS BITHEALTH' ? 'is-active' : ''}" data-cal-fproj="LMS BITHEALTH">
                <span class="chip-dot" style="background:#FA7014;"></span>LMS BITHEALTH
              </button>
              <button class="cal-chip chip--amor ${state.filterProject === 'AMOR BAKERY' ? 'is-active' : ''}" data-cal-fproj="AMOR BAKERY">
                <span class="chip-dot" style="background:#A0522D;"></span>AMOR BAKERY
              </button>
              <button class="cal-chip chip--sit ${state.filterProject === 'ERP WICEND' ? 'is-active' : ''}" data-cal-fproj="ERP WICEND">
                <span class="chip-dot" style="background:#22C55E;"></span>ERP WICEND
              </button>
              <button class="cal-chip chip--iqro ${state.filterProject === 'LEARNING IQROLIFE' ? 'is-active' : ''}" data-cal-fproj="LEARNING IQROLIFE">
                <span class="chip-dot" style="background:#199E70;"></span>LEARNING IQROLIFE
              </button>
              <button class="cal-chip chip--kss ${state.filterProject === 'SI KSS' ? 'is-active' : ''}" data-cal-fproj="SI KSS">
                <span class="chip-dot" style="background:#D97706;"></span>SI KSS
              </button>
            </div>
          </div>

          <div class="cal-filter-section">
            <span class="cal-filter-label">Prioritas:</span>
            <div class="cal-chips">
              <button class="cal-chip ${state.filterPriority === 'all' ? 'is-active' : ''}" data-cal-fprio="all">Semua</button>
              <button class="cal-chip chip--p0 ${state.filterPriority === 'P0' ? 'is-active' : ''}" data-cal-fprio="P0">🔴 P0</button>
              <button class="cal-chip chip--p1 ${state.filterPriority === 'P1' ? 'is-active' : ''}" data-cal-fprio="P1">🟡 P1</button>
              <button class="cal-chip chip--p2 ${state.filterPriority === 'P2' ? 'is-active' : ''}" data-cal-fprio="P2">🟢 P2</button>
            </div>
          </div>

          <div class="cal-filter-section">
            <span class="cal-filter-label">Status:</span>
            <div class="cal-chips">
              <button class="cal-chip ${state.filterStatus === 'all' ? 'is-active' : ''}" data-cal-fstat="all">Semua</button>
              <button class="cal-chip chip--stat ${state.filterStatus === 'open' ? 'is-active' : ''}" data-cal-fstat="open">Terbuka</button>
              <button class="cal-chip chip--stat ${state.filterStatus === 'done' ? 'is-active' : ''}" data-cal-fstat="done">Selesai</button>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function renderMonthView() {
    const cur = state.cursorDate;
    const year = cur.getFullYear();
    const month = cur.getMonth();

    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);

    let startDayIdx = firstDay.getDay() - 1;
    if (startDayIdx === -1) startDayIdx = 6;

    const daysInMonth = lastDay.getDate();
    const prevMonthLastDay = new Date(year, month, 0).getDate();

    let gridHtml = '<div class="cal-month-header-row">';
    DAY_SHORT.forEach(d => {
      gridHtml += `<div class="cal-month-col-head">${d}</div>`;
    });
    gridHtml += '</div><div class="cal-month-grid">';

    for (let i = startDayIdx - 1; i >= 0; i--) {
      const dayNum = prevMonthLastDay - i;
      const prevDate = new Date(year, month - 1, dayNum);
      const ds = toDateStr(prevDate);
      gridHtml += renderMonthCell(prevDate, ds, true);
    }

    for (let d = 1; d <= daysInMonth; d++) {
      const thisDate = new Date(year, month, d);
      const ds = toDateStr(thisDate);
      gridHtml += renderMonthCell(thisDate, ds, false);
    }

    const totalCells = startDayIdx + daysInMonth;
    const remaining = (7 - (totalCells % 7)) % 7;
    for (let j = 1; j <= remaining; j++) {
      const nextDate = new Date(year, month + 1, j);
      const ds = toDateStr(nextDate);
      gridHtml += renderMonthCell(nextDate, ds, true);
    }

    gridHtml += '</div>';
    return `<div class="card cal-content-card">${gridHtml}</div>`;
  }

  function renderMonthCell(dateObj, dateStr, isOtherMonth) {
    const isToday = dateStr === state.todayDateStr;
    const tix = getTicketsForDate(dateStr);
    const evs = getEventsForDate(dateStr);
    const totalItems = tix.length + evs.length;

    let itemsHtml = '';
    const maxShow = 3;
    const displayedTix = tix.slice(0, maxShow);

    displayedTix.forEach(t => {
      const pClass = projectColorClass(t.project);
      const prio = (t.priority || 'P2').toLowerCase();
      const isDone = t.status === 'done';
      itemsHtml += `
        <div class="cal-month-pill ${pClass} ${isDone ? 'is-done' : ''}" data-ticket-id="${U.esc(t.id)}" title="${U.esc(t.id)}: ${U.esc(t.title)} (${t.project || 'Project'})">
          <span class="pill-prio-dot ${prio}"></span>
          <span class="pill-text">${U.esc(t.id)} ${U.esc(t.title)}</span>
        </div>
      `;
    });

    if (tix.length > maxShow) {
      itemsHtml += `<div class="cal-month-more" data-goto-day="${dateStr}">+${tix.length - maxShow} task lagi</div>`;
    }

    return `
      <div class="cal-month-cell ${isOtherMonth ? 'is-other-month' : ''} ${isToday ? 'is-today' : ''}" data-date="${dateStr}">
        <div class="cal-cell-header">
          <span class="cal-cell-num" data-goto-day="${dateStr}">${dateObj.getDate()}</span>
          ${totalItems > 0 ? `<span class="cal-cell-badge">${totalItems}</span>` : ''}
        </div>
        <div class="cal-cell-body">
          ${itemsHtml}
        </div>
      </div>
    `;
  }

  function renderWeekView() {
    const mon = getMondayOfWeek(state.cursorDate);
    const weekDays = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(mon);
      d.setDate(mon.getDate() + i);
      weekDays.push(d);
    }

    let colsHtml = '';
    weekDays.forEach((d, idx) => {
      const ds = toDateStr(d);
      const isToday = ds === state.todayDateStr;
      const tix = getTicketsForDate(ds);
      const evs = getEventsForDate(ds);

      let cardsHtml = '';

      if (evs.length > 0) {
        evs.forEach(e => {
          const rawSum = e.summary || e.title || 'Meeting';
          const cleanSum = rawSum.replace(/\[SIT Widya\]/gi, '[ERP WICEND]').replace(/SIT Widya Cendekia/gi, 'ERP WICEND').replace(/SIT Widya/gi, 'ERP WICEND');
          cardsHtml += `
            <div class="cal-event-card">
              <div class="cal-card-meta">
                <span class="badge badge--muted">🎥 Meeting</span>
                <span class="cal-card-time">${U.esc(e.time || e.timeRange || 'All Day')}</span>
              </div>
              <div class="cal-card-title">${U.esc(cleanSum)}</div>
            </div>
          `;
        });
      }

      if (tix.length > 0) {
        const sorted = tix.slice().sort((a, b) => {
          const pa = (a.priority || 'P2').toUpperCase();
          const pb = (b.priority || 'P2').toUpperCase();
          const rank = { P0: 0, P1: 1, P2: 2 };
          return (rank[pa] ?? 3) - (rank[pb] ?? 3);
        });

        sorted.forEach(t => {
          const pClass = projectColorClass(t.project);
          const isDone = t.status === 'done';
          cardsHtml += `
            <div class="cal-task-card ${pClass} ${isDone ? 'is-done' : ''}" data-ticket-id="${U.esc(t.id)}">
              <div class="cal-card-head">
                <span class="cal-card-id">${U.esc(t.id)}</span>
                <div class="cal-card-badges">
                  ${priorityBadgeHtml(t.priority)}
                </div>
              </div>
              <div class="cal-card-title">${U.esc(t.title)}</div>
              <div class="cal-card-project">
                <span class="project-tag ${pClass}">${U.esc(t.project || 'Project')}</span>
              </div>
              <div class="cal-card-footer">
                ${statusBadgeHtml(t.status)}
                <button class="cal-card-edit-btn" data-edit-ticket="${U.esc(t.id)}" title="Edit Tiket">✏️ Edit</button>
              </div>
            </div>
          `;
        });
      }

      if (tix.length === 0 && evs.length === 0) {
        cardsHtml = `<div class="cal-col-empty">Tidak ada task</div>`;
      }

      colsHtml += `
        <div class="cal-week-col ${isToday ? 'is-today' : ''}" data-date="${ds}">
          <div class="cal-week-col-head">
            <div class="cal-day-name">${DAY_SHORT[idx]}</div>
            <div class="cal-day-date ${isToday ? 'is-today-circle' : ''}" data-goto-day="${ds}">${d.getDate()}</div>
            <div class="cal-day-count">${tix.length + evs.length} task</div>
          </div>
          <div class="cal-week-col-body">
            ${cardsHtml}
          </div>
        </div>
      `;
    });

    return `
      <div class="card cal-content-card">
        <div class="cal-week-grid">
          ${colsHtml}
        </div>
      </div>
    `;
  }

  function renderDayView() {
    const cur = state.cursorDate;
    const ds = toDateStr(cur);
    const isToday = ds === state.todayDateStr;
    const tix = getTicketsForDate(ds);
    const evs = getEventsForDate(ds);

    const p0Count = tix.filter(t => (t.priority || '').toUpperCase() === 'P0').length;
    const p1Count = tix.filter(t => (t.priority || '').toUpperCase() === 'P1').length;
    const p2Count = tix.filter(t => (t.priority || '').toUpperCase() === 'P2').length;
    const doneCount = tix.filter(t => t.status === 'done').length;

    let itemsHtml = '';

    if (evs.length > 0) {
      itemsHtml += `
        <div class="cal-day-section-title">🎥 Pertemuan & Jadwal Kalender (${evs.length})</div>
        <div class="cal-day-events-grid">
      `;
      evs.forEach(e => {
        const rawSum = e.summary || e.title || 'Meeting';
        const cleanSum = rawSum.replace(/\[SIT Widya\]/gi, '[ERP WICEND]').replace(/SIT Widya Cendekia/gi, 'ERP WICEND').replace(/SIT Widya/gi, 'ERP WICEND');
        itemsHtml += `
          <div class="cal-day-event-row">
            <span class="cal-day-time">${U.esc(e.time || e.timeRange || 'Scheduled')}</span>
            <div class="cal-day-event-content">
              <strong>${U.esc(cleanSum)}</strong>
              ${e.desc ? `<p class="cal-day-desc">${U.esc(e.desc.replace(/SIT Widya Cendekia/gi, 'ERP WICEND').replace(/SIT Widya/gi, 'ERP WICEND'))}</p>` : ''}
            </div>
          </div>
        `;
      });
      itemsHtml += `</div>`;
    }

    itemsHtml += `
      <div class="cal-day-section-title">📋 Daftar Task & Tiket (${tix.length})</div>
    `;

    if (tix.length === 0) {
      itemsHtml += Comp.emptyState({
        icon: '☀️',
        title: 'Tidak ada task untuk tanggal ini',
        hint: 'Gunakan filter atau navigasi ke hari lain.',
      });
    } else {
      itemsHtml += `<div class="cal-day-task-list">`;
      tix.forEach(t => {
        const pClass = projectColorClass(t.project);
        const isDone = t.status === 'done';
        itemsHtml += `
          <div class="cal-day-task-card ${pClass} ${isDone ? 'is-done' : ''}" data-ticket-id="${U.esc(t.id)}">
            <div class="cal-day-task-left">
              <div class="cal-day-task-badges">
                ${priorityBadgeHtml(t.priority)}
                <span class="project-tag ${pClass}">${U.esc(t.project || 'Project')}</span>
                <span class="ticket-id-tag">${U.esc(t.id)}</span>
                ${statusBadgeHtml(t.status)}
              </div>
              <h3 class="cal-day-task-title">${U.esc(t.title)}</h3>
              ${t.notes ? `<div class="cal-day-task-notes">💬 ${U.esc(t.notes)}</div>` : ''}
              <div class="cal-day-task-meta">
                <span>👤 ${U.esc(t.owner || 'Unassigned')}</span>
                ${t.due ? `<span>⏰ Due: ${U.esc(t.due)}</span>` : ''}
              </div>
            </div>
            <div class="cal-day-task-actions">
              <button class="cal-btn-edit" data-edit-ticket="${U.esc(t.id)}">✏️ Edit Tiket</button>
            </div>
          </div>
        `;
      });
      itemsHtml += `</div>`;
    }

    return `
      <div class="card cal-content-card">
        <div class="cal-day-stats-bar">
          <div class="cal-day-stat">
            <span class="stat-num">${tix.length}</span>
            <span class="stat-lbl">Total Tasks</span>
          </div>
          <div class="cal-day-stat">
            <span class="stat-num p0">${p0Count}</span>
            <span class="stat-lbl">Prioritas P0</span>
          </div>
          <div class="cal-day-stat">
            <span class="stat-num p1">${p1Count}</span>
            <span class="stat-lbl">Prioritas P1</span>
          </div>
          <div class="cal-day-stat">
            <span class="stat-num p2">${p2Count}</span>
            <span class="stat-lbl">Prioritas P2</span>
          </div>
          <div class="cal-day-stat">
            <span class="stat-num done">${doneCount}</span>
            <span class="stat-lbl">Selesai</span>
          </div>
        </div>

        ${itemsHtml}
      </div>
    `;
  }

  function showTicketDrawer(ticketId) {
    const t = state.tickets.find(item => item.id === ticketId);
    if (!t) return;

    const pClass = projectColorClass(t.project);
    const html = `
      <div class="stack" style="padding: 4px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
          <div>
            <div style="display:flex; gap:8px; align-items:center; margin-bottom:8px;">
              <span class="ticket-id-tag" style="font-size:14px;">${U.esc(t.id)}</span>
              ${priorityBadgeHtml(t.priority)}
              ${statusBadgeHtml(t.status)}
              <span class="project-tag ${pClass}">${U.esc(t.project || 'Project')}</span>
            </div>
            <h2 style="font-size:18px; margin:0 0 8px 0; color:var(--text-primary); line-height:1.4;">${U.esc(t.title)}</h2>
          </div>
          <button class="btn btn-primary" onclick="openTicketEditor('${U.esc(t.id)}')" style="white-space:nowrap;">✏️ Edit Tiket</button>
        </div>

        <div class="card" style="background:var(--bg-glass); border:1px solid var(--border); padding:16px; border-radius:8px; margin-bottom:12px;">
          <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:12px;">
            <div><b style="color:var(--text-secondary);">Owner / PIC:</b><br>${U.esc(t.owner || '-')}</div>
            <div><b style="color:var(--text-secondary);">Tenggat Waktu (Due):</b><br>${U.esc(t.due || '-')}</div>
            <div><b style="color:var(--text-secondary);">Mulai (Start Date):</b><br>${U.esc(t.start_date || '-')}</div>
            <div><b style="color:var(--text-secondary);">Inisiatif:</b><br>${U.esc(t.initiative_id || '-')}</div>
          </div>
          ${t.notes ? `<div style="margin-top:14px; border-top:1px solid rgba(255,255,255,0.06); padding-top:12px;"><b style="color:var(--text-secondary);">Catatan:</b><br><span style="color:var(--text-primary); line-height:1.5;">${U.esc(t.notes)}</span></div>` : ''}
          ${t.source_url ? `<div style="margin-top:10px;"><b style="color:var(--text-secondary);">Link Sumber / PR:</b><br><a href="${U.esc(t.source_url)}" target="_blank" rel="noopener" style="color:var(--link); word-break:break-all;">${U.esc(t.source_url)}</a></div>` : ''}
          ${t.calendar_event_link ? `<div style="margin-top:10px;"><b style="color:var(--text-secondary);">Event Kalender:</b><br><a href="${U.esc(t.calendar_event_link)}" target="_blank" rel="noopener" style="color:var(--link);">Google Calendar Event</a></div>` : ''}
          ${t.figma_reference ? `<div style="margin-top:10px;"><b style="color:var(--text-secondary);">Figma:</b><br><a href="${U.esc(t.figma_reference)}" target="_blank" rel="noopener" style="color:var(--link); word-break:break-all;">Buka Desain Figma</a></div>` : ''}
        </div>
      </div>
    `;

    Drawer.openWide(`${t.id} - ${t.title}`, html);
  }

  function render() {
    const panel = document.getElementById('tab-calendar');
    if (!panel) return;

    if (state.loading) {
      panel.innerHTML = `
        <div class="skeleton" style="padding: 24px;">
          <div class="skeleton-line" style="height: 48px; margin-bottom: 20px;"></div>
          <div class="skeleton-line w-80" style="height: 32px; margin-bottom: 16px;"></div>
          <div class="skeleton-line" style="height: 280px;"></div>
        </div>
      `;
      return;
    }

    if (state.error) {
      panel.innerHTML = `
        <div class="load-error">Gagal memuat kalender: ${U.esc(state.error)}</div>
      `;
      return;
    }

    let viewHtml = '';
    if (state.view === 'month') {
      viewHtml = renderMonthView();
    } else if (state.view === 'day') {
      viewHtml = renderDayView();
    } else {
      viewHtml = renderWeekView();
    }

    panel.innerHTML = `
      <div class="stack cal-root-container">
        ${renderHeaderHtml()}
        ${viewHtml}
      </div>
    `;
  }

  async function loadData() {
    state.loading = true;
    render();

    try {
      const nowWib = new Date();
      state.todayDateStr = toDateStr(nowWib);

      const trkRes = await U.fetchJSON('/api/tracker');
      state.tickets = (trkRes && trkRes.tickets) || [];

      try {
        const calRes = await U.fetchJSON('/api/calendar', { timeoutMs: 15000 });
        state.events = (calRes && calRes.events) || [];
      } catch {
        state.events = [];
      }

      state.loading = false;
      state.error = null;
    } catch (err) {
      state.loading = false;
      state.error = err.message || String(err);
    }

    render();
  }

  document.addEventListener('click', e => {
    const panel = document.getElementById('tab-calendar');
    if (!panel || !panel.contains(e.target)) return;

    const viewBtn = e.target.closest('[data-cal-view]');
    if (viewBtn) {
      state.view = viewBtn.dataset.calView;
      render();
      return;
    }

    const navBtn = e.target.closest('[data-cal-action]');
    if (navBtn) {
      const act = navBtn.dataset.calAction;
      const cur = state.cursorDate;
      if (act === 'today') {
        state.cursorDate = new Date();
      } else if (act === 'prev') {
        if (state.view === 'month') {
          state.cursorDate = new Date(cur.getFullYear(), cur.getMonth() - 1, 1);
        } else if (state.view === 'week') {
          const d = new Date(cur);
          d.setDate(d.getDate() - 7);
          state.cursorDate = d;
        } else {
          const d = new Date(cur);
          d.setDate(d.getDate() - 1);
          state.cursorDate = d;
        }
      } else if (act === 'next') {
        if (state.view === 'month') {
          state.cursorDate = new Date(cur.getFullYear(), cur.getMonth() + 1, 1);
        } else if (state.view === 'week') {
          const d = new Date(cur);
          d.setDate(d.getDate() + 7);
          state.cursorDate = d;
        } else {
          const d = new Date(cur);
          d.setDate(d.getDate() + 1);
          state.cursorDate = d;
        }
      }
      render();
      return;
    }

    const fproj = e.target.closest('[data-cal-fproj]');
    if (fproj) {
      state.filterProject = fproj.dataset.calFproj;
      render();
      return;
    }

    const fprio = e.target.closest('[data-cal-fprio]');
    if (fprio) {
      state.filterPriority = fprio.dataset.calFprio;
      render();
      return;
    }

    const fstat = e.target.closest('[data-cal-fstat]');
    if (fstat) {
      state.filterStatus = fstat.dataset.calFstat;
      render();
      return;
    }

    const gotoDay = e.target.closest('[data-goto-day]');
    if (gotoDay) {
      const ds = gotoDay.dataset.gotoDay;
      const d = parseDate(ds);
      if (d) {
        state.cursorDate = d;
        state.view = 'day';
        render();
      }
      return;
    }

    const editBtn = e.target.closest('[data-edit-ticket]');
    if (editBtn) {
      e.stopPropagation();
      const tid = editBtn.dataset.editTicket;
      if (window.openTicketEditor) {
        window.openTicketEditor(tid);
      }
      return;
    }

    const taskCard = e.target.closest('[data-ticket-id]');
    if (taskCard) {
      const tid = taskCard.dataset.ticketId;
      showTicketDrawer(tid);
      return;
    }
  });

  window.addEventListener('psb:ticket-saved', () => {
    loadData();
  });

  window.Tabs.calendar = {
    load() {
      loadData();
    },
    render() {
      render();
    }
  };
})();
