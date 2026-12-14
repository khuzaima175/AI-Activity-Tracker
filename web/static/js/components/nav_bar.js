/**
 * Linear-Grade Topbar, Sidebar, and Footer Status Bar.
 */

import { store, renderIcon, escapeHtml } from '../state.js';
import { fetchStatus, fetchTimeline, fetchAuditReport, triggerManualAudit } from '../api.js';
import { openAuditPreview } from './audit_preview.js';
import { APPEARANCE_PRESETS, BACKDROP_OPTIONS, getAppearance, setAppearance, applyPreset } from './appearance.js';

export function initNavBar(topbarEl, sidebarEl, statusbarEl, toastEl, bottomNavEl) {
  let lastTopbarHash = '';
  let lastSidebarHash = '';
  let lastStatusbarHash = '';
  let lastBottomNavHash = '';
  // --------------------------------------------------------------------------
  // 1. Toast Notification Subscriptions
  // --------------------------------------------------------------------------
  if (toastEl) {
    let activeToastTimer = null;
    store.subscribe((state) => {
      if (state.toast) {
        toastEl.innerHTML = `
          <div class="toast-item ${state.toast.type}">
            <span>${escapeHtml(state.toast.message)}</span>
          </div>
        `;
        clearTimeout(activeToastTimer);
        activeToastTimer = setTimeout(() => {
          toastEl.innerHTML = '';
        }, 4000);
      }
    });
  }

  // --------------------------------------------------------------------------
  // 2. Main Render Function for Topbar, Sidebar & Footer
  // --------------------------------------------------------------------------
  function render(state) {
    const { selectedDate, availableDates, connectionState, isAuditing, auditReport, activeNavRoute, statusData } = state;

    // --- Topbar Rendering ---
    if (topbarEl) {
      const topbarHash = JSON.stringify({
        selectedDate,
        availableDates,
        connectionState,
        isAuditing,
        hasReport: Boolean(auditReport && auditReport.exists),
        score: auditReport?.focus_score,
      });

      if (topbarHash !== lastTopbarHash) {
        lastTopbarHash = topbarHash;

        const currentLiveDateStr = availableDates.length > 0 ? availableDates[0] : null;
        const historicalDates = availableDates.filter((d) => d !== 'today' && d !== currentLiveDateStr);

        let dateOptions = `<option value="today" ${selectedDate === 'today' ? 'selected' : ''}>Today (Live)</option>`;
        for (const d of historicalDates) {
          dateOptions += `<option value="${d}" ${selectedDate === d ? 'selected' : ''}>${d}</option>`;
        }

        let connClass = 'connected';
        let connLabel = 'Live';
        if (connectionState === 'connecting') {
          connClass = 'connecting';
          connLabel = 'Reconnecting...';
        } else if (connectionState === 'disconnected') {
          connClass = 'disconnected';
          connLabel = 'Offline';
        }

        const hasReport = auditReport && auditReport.exists;
        const scoreBadge = hasReport && auditReport.focus_score !== 'N/A' ? ` (${auditReport.focus_score}/10)` : '';

        topbarEl.innerHTML = `
          <div class="topbar-brand">
            <div class="topbar-logomark">
              ${renderIcon('activity')}
            </div>
            <div class="topbar-title-group">
              <span class="topbar-app-name">
                <span class="brand-full">The Silent AI Daily Auditor</span>
                <span class="brand-short">Silent Auditor</span>
              </span>
              <span class="topbar-subtitle">Executive Chronicle</span>
            </div>
          </div>

          <div class="topbar-controls">
            <div class="live-indicator ${connClass}" title="SSE Live stream status">
              <span class="live-dot"></span>
              <span>${connLabel}</span>
            </div>

            <div class="topbar-date-picker-wrap">
              <select class="topbar-date-select desktop-date-select" id="datePickerSelect" aria-label="Select Date">
                ${dateOptions}
              </select>
              <button class="topbar-date-chip mobile-date-chip" id="mobileDateChipBtn" type="button" aria-label="Choose Date View">
                <span>${selectedDate === 'today' ? 'Today' : selectedDate}</span>
                ${renderIcon('chevron-down')}
              </button>
            </div>

            <button class="btn-ghost" id="viewReportTopBtn" title="View executive chronicle markdown report">
              ${renderIcon('file-text')}
              <span>${hasReport ? `Report${scoreBadge}` : 'Report'}</span>
            </button>

            <button class="btn-primary-subtle" id="auditNowTopBtn" ${isAuditing ? 'disabled' : ''} title="Force immediate Gemini focus audit">
              ${renderIcon(isAuditing ? 'refresh' : 'sparkles')}
              <span>${isAuditing ? 'Synthesizing...' : 'Audit now'}</span>
            </button>

            <button class="btn-ghost topbar-icon-btn" id="settingsTopBtn" type="button" title="System &amp; Privacy Settings" aria-label="System and Privacy Settings">
              ${renderIcon('settings')}
            </button>
          </div>
        `;

        // Topbar Event Listeners
        const dateSelect = topbarEl.querySelector('#datePickerSelect');
        if (dateSelect) {
          dateSelect.onchange = async (e) => {
            const newDate = e.target.value;
            store.setState({ selectedDate: newDate, activeCategoryFilter: null, activeAppFilter: null });
            try {
              const [status, timeline, audit] = await Promise.all([
                fetchStatus(newDate),
                fetchTimeline(newDate),
                fetchAuditReport(newDate),
              ]);
              store.setState({ statusData: status, timelineData: timeline, auditReport: audit });
              store.showToast(`Switched view to ${newDate}`, 'ok');
            } catch (err) {
              console.error('[NavBar] Date switch error:', err);
              store.showToast(`Failed to load ${newDate}`, 'danger');
            }
          };
        }

        // Mobile Date Sheet Trigger
        const mobileDateBtn = topbarEl.querySelector('#mobileDateChipBtn');
        if (mobileDateBtn) {
          mobileDateBtn.onclick = () => {
            let sheet = document.getElementById('mobileDateSheetRoot');
            if (!sheet) {
              sheet = document.createElement('div');
              sheet.id = 'mobileDateSheetRoot';
              document.body.appendChild(sheet);
            }
            const currentLiveDateStr = availableDates.length > 0 ? availableDates[0] : null;
            const dates = [
              { id: 'today', label: 'Today (Live)' },
              ...availableDates.filter((d) => d !== 'today' && d !== currentLiveDateStr).map((d) => ({ id: d, label: d })),
            ];
            sheet.innerHTML = `
              <div class="date-sheet-backdrop" id="closeDateSheetBackdrop"></div>
              <div class="date-sheet-modal">
                <div class="date-sheet-header">
                  <span class="date-sheet-title">Select Timeline View</span>
                  <button class="btn-ghost" id="closeDateSheetBtn" style="padding: 4px;" type="button">
                    ${renderIcon('x')}
                  </button>
                </div>
                <div class="date-sheet-list">
                  ${dates
                    .map(
                      (d) => `
                    <button class="date-sheet-item ${d.id === selectedDate ? 'active' : ''}" data-date="${d.id}" type="button">
                      <span>${d.label}</span>
                      ${d.id === selectedDate ? renderIcon('check') : ''}
                    </button>
                  `
                    )
                    .join('')}
                </div>
              </div>
            `;
            const closeSheet = () => {
              sheet.innerHTML = '';
            };
            const backdrop = sheet.querySelector('#closeDateSheetBackdrop');
            if (backdrop) backdrop.onclick = closeSheet;
            const closeBtn = sheet.querySelector('#closeDateSheetBtn');
            if (closeBtn) closeBtn.onclick = closeSheet;

            sheet.querySelectorAll('.date-sheet-item').forEach((item) => {
              item.onclick = async () => {
                const newDate = item.dataset.date;
                closeSheet();
                if (newDate === selectedDate) return;
                store.setState({ selectedDate: newDate, activeCategoryFilter: null, activeAppFilter: null });
                try {
                  const [status, timeline, audit] = await Promise.all([
                    fetchStatus(newDate),
                    fetchTimeline(newDate),
                    fetchAuditReport(newDate),
                  ]);
                  store.setState({ statusData: status, timelineData: timeline, auditReport: audit });
                  store.showToast(`Switched view to ${newDate}`, 'ok');
                } catch (err) {
                  store.showToast(`Failed to load ${newDate}`, 'danger');
                }
              };
            });
          };
        }

        const viewReportBtn = topbarEl.querySelector('#viewReportTopBtn');
        if (viewReportBtn) {
          viewReportBtn.onclick = () => {
            store.setState({ activeNavRoute: 'reports', isDrawerOpen: false });
            window.scrollTo({ top: 0, behavior: 'auto' });
          };
        }

        const settingsTopBtn = topbarEl.querySelector('#settingsTopBtn');
        if (settingsTopBtn) {
          settingsTopBtn.onclick = () => {
            store.setState({ isSettingsOpen: true });
          };
        }

        const auditNowBtn = topbarEl.querySelector('#auditNowTopBtn');
        if (auditNowBtn) {
          auditNowBtn.onclick = async () => {
            if (store.getState().isAuditing) return;
            let previewId;
            try { previewId=await openAuditPreview(); }
            catch(error){store.showToast(error.message,'warn');return;}
            if(!previewId)return;
            store.setState({ isAuditing: true });
            store.showToast('Synthesizing AI daily audit...', 'ok');
            try {
              const res = await triggerManualAudit(previewId);
              if (res.success && res.report_markdown) {
                store.setState({
                  auditReport: {
                    date: res.date,
                    focus_score: res.focus_score || 'N/A',
                    report_markdown: res.report_markdown,
                    exists: true,
                  },
                  activeNavRoute: 'reports',
                  isDrawerOpen: false,
                });
                store.showToast('Audit report synthesized successfully!', 'ok');
              }
            } catch (err) {
              store.showToast(`Audit failed: ${err.message}`, 'danger');
            } finally {
              store.setState({ isAuditing: false });
            }
          };
        }
      }
    }

    // --- Sidebar Rendering ---
    if (sidebarEl && activeNavRoute !== lastSidebarHash) {
      lastSidebarHash = activeNavRoute;
      sidebarEl.innerHTML = `
        <div class="sidebar-nav">
          <a class="sidebar-nav-item ${activeNavRoute === 'today' ? 'active' : ''}" data-route="today">
            ${renderIcon('activity')}
            <span>Today</span>
          </a>
          <a class="sidebar-nav-item ${activeNavRoute === 'timeline' ? 'active' : ''}" data-route="timeline">
            ${renderIcon('calendar')}
            <span>Timeline</span>
          </a>
          <a class="sidebar-nav-item ${activeNavRoute === 'sessions' ? 'active' : ''}" data-route="sessions">
            ${renderIcon('activity')}<span>Sessions</span>
          </a>
          <a class="sidebar-nav-item ${activeNavRoute === 'reports' ? 'active' : ''}" data-route="reports">
            ${renderIcon('file-text')}
            <span>Reports</span>
          </a>
        </div>

        <div class="sidebar-footer-links">
          <div class="appearance-popover" id="appearancePopover" role="dialog" aria-label="Appearance presets" aria-hidden="true">
            <div>
              <div class="appearance-pop-title">Theme preset</div>
              <div class="appearance-presets-grid">
                ${APPEARANCE_PRESETS.map((p) => `
                  <button type="button" class="appearance-preset-btn" data-preset="${p.id}" title="${p.label}">
                    <span class="appearance-preset-dot" style="background:${p.swatch};"></span>
                    <span>${p.label.split(' ')[0]}</span>
                  </button>
                `).join('')}
              </div>
            </div>
            <div class="appearance-pop-row">
              <span>Mode</span>
              <div class="appearance-segmented" role="group" aria-label="Color mode">
                <button type="button" data-theme-mode="system">Auto</button>
                <button type="button" data-theme-mode="dark">Dark</button>
                <button type="button" data-theme-mode="light">Light</button>
              </div>
            </div>
            <div class="appearance-pop-row">
              <label for="quickBackdropSelect">Backdrop</label>
              <select id="quickBackdropSelect" class="appearance-pop-select">
                ${BACKDROP_OPTIONS.map((b) => `<option value="${b.id}">${b.label}</option>`).join('')}
              </select>
            </div>
            <div class="appearance-pop-row">
              <span>Motion</span>
              <div class="appearance-segmented" role="group" aria-label="Backdrop motion">
                <button type="button" data-motion-mode="ambient">Ambient</button>
                <button type="button" data-motion-mode="still">Still</button>
              </div>
            </div>
          </div>

          <button type="button" class="sidebar-appearance-btn" id="appearanceToggleBtn" aria-expanded="false" aria-controls="appearancePopover" title="Theme &amp; backdrop">
            <span class="sidebar-appearance-btn-left">
              <span class="sidebar-appearance-swatch"></span>
              <span class="sidebar-appearance-label">Theme &amp; Scene</span>
            </span>
            ${renderIcon('chevron-right')}
          </button>

          <div class="sidebar-privacy-badge">
            ${renderIcon('lock')}
            <span>Local-first capture</span>
          </div>
        </div>
      `;

      const pop = sidebarEl.querySelector('#appearancePopover');
      const popBtn = sidebarEl.querySelector('#appearanceToggleBtn');
      const syncPopoverControls = () => {
        const cur = getAppearance();
        pop.querySelectorAll('[data-preset]').forEach((btn) => {
          const p = APPEARANCE_PRESETS.find((x) => x.id === btn.dataset.preset);
          const match = p && p.palette === cur.palette && p.accent === cur.accent && p.backdrop === cur.backdrop;
          btn.classList.toggle('active', Boolean(match));
        });
        pop.querySelectorAll('[data-theme-mode]').forEach((btn) => {
          btn.classList.toggle('active', btn.dataset.themeMode === cur.theme);
        });
        pop.querySelectorAll('[data-motion-mode]').forEach((btn) => {
          btn.classList.toggle('active', btn.dataset.motionMode === cur.motion);
        });
        const bdSel = pop.querySelector('#quickBackdropSelect');
        if (bdSel) bdSel.value = cur.backdrop;
      };
      syncPopoverControls();

      const setPopOpen = (open) => {
        pop.classList.toggle('open', open);
        pop.setAttribute('aria-hidden', String(!open));
        popBtn.setAttribute('aria-expanded', String(open));
      };

      popBtn.onclick = (e) => {
        e.stopPropagation();
        setPopOpen(!pop.classList.contains('open'));
      };
      pop.onclick = (e) => e.stopPropagation();
      pop.querySelectorAll('[data-preset]').forEach((btn) => {
        btn.onclick = () => applyPreset(btn.dataset.preset);
      });
      pop.querySelectorAll('[data-theme-mode]').forEach((btn) => {
        btn.onclick = () => setAppearance({ theme: btn.dataset.themeMode });
      });
      pop.querySelectorAll('[data-motion-mode]').forEach((btn) => {
        btn.onclick = () => setAppearance({ motion: btn.dataset.motionMode });
      });
      const bdSel = pop.querySelector('#quickBackdropSelect');
      if (bdSel) bdSel.onchange = () => setAppearance({ backdrop: bdSel.value });

      if (!sidebarEl.dataset.popBound) {
        sidebarEl.dataset.popBound = '1';
        window.addEventListener('agy:appearancechange', () => {
          const livePop = sidebarEl.querySelector('#appearancePopover');
          if (!livePop) return;
          const cur = getAppearance();
          livePop.querySelectorAll('[data-preset]').forEach((btn) => {
            const p = APPEARANCE_PRESETS.find((x) => x.id === btn.dataset.preset);
            btn.classList.toggle('active', Boolean(p && p.palette === cur.palette && p.accent === cur.accent && p.backdrop === cur.backdrop));
          });
          livePop.querySelectorAll('[data-theme-mode]').forEach((btn) => btn.classList.toggle('active', btn.dataset.themeMode === cur.theme));
          livePop.querySelectorAll('[data-motion-mode]').forEach((btn) => btn.classList.toggle('active', btn.dataset.motionMode === cur.motion));
          const sel = livePop.querySelector('#quickBackdropSelect');
          if (sel) sel.value = cur.backdrop;
        });
        document.addEventListener('click', () => {
          const livePop = sidebarEl.querySelector('#appearancePopover');
          const liveBtn = sidebarEl.querySelector('#appearanceToggleBtn');
          if (livePop && livePop.classList.contains('open')) {
            livePop.classList.remove('open');
            livePop.setAttribute('aria-hidden', 'true');
            liveBtn?.setAttribute('aria-expanded', 'false');
          }
        });
        document.addEventListener('keydown', (e) => {
          if (e.key === 'Escape') {
            const livePop = sidebarEl.querySelector('#appearancePopover');
            const liveBtn = sidebarEl.querySelector('#appearanceToggleBtn');
            if (livePop && livePop.classList.contains('open')) {
              livePop.classList.remove('open');
              livePop.setAttribute('aria-hidden', 'true');
              liveBtn?.setAttribute('aria-expanded', 'false');
            }
          }
        });
      }

      // Sidebar item click listeners
      const items = sidebarEl.querySelectorAll('.sidebar-nav-item');
      items.forEach((item) => {
        item.onclick = (e) => {
          e.preventDefault();
          const route = item.dataset.route;
          if (route === 'today') {
            store.setState({ activeNavRoute: 'today' });
            window.scrollTo({ top: 0, behavior: 'auto' });
          } else if (route === 'timeline') {
            store.setState({ activeNavRoute: 'timeline' });
            const tl = document.getElementById('timelineRoot');
            if (tl) tl.scrollIntoView({ behavior: 'auto' });
          } else if (route === 'sessions') {
            store.setState({ activeNavRoute: 'sessions' });
          } else if (route === 'reports') {
            store.setState({ activeNavRoute: 'reports', isDrawerOpen: false });
            window.scrollTo({ top: 0, behavior: 'auto' });
          }
        };
      });
    }

    // --- Footer Status Bar Rendering ---
    if (statusbarEl) {
      const totalSwitches = statusData?.cognitive_flow?.total_switches || 0;
      const statusbarHash = `${totalSwitches}_${connectionState}`;

      if (statusbarHash !== lastStatusbarHash) {
        lastStatusbarHash = statusbarHash;
        const nowTime = new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', hour12: true });

        statusbarEl.innerHTML = `
          <div class="statusbar-left">
            <span>Silent AI Auditor</span>
            <span class="statusbar-divider">&bull;</span>
            <span>${connectionState === 'connected' ? 'Live API' : 'Offline API'}</span>
            <span class="statusbar-divider">&bull;</span>
            <span>${totalSwitches} switches today</span>
          </div>
          <div class="statusbar-right">
            <span>${statusData?.settings?.cloud_sync ? 'Cloud sync enabled' : 'Local logs · cloud sync off'}</span>
            <span class="statusbar-divider">&bull;</span>
            <span>${connectionState === 'connected' ? 'Live connection' : 'Reconnecting'}</span>
            <span class="statusbar-divider">&bull;</span>
            <span>v2.1.0</span>
          </div>
        `;
      }
    }

    // --- Mobile Bottom Navigation Rendering ---
    if (bottomNavEl && activeNavRoute !== lastBottomNavHash) {
      lastBottomNavHash = activeNavRoute;
      bottomNavEl.innerHTML = `
        <button class="mobile-nav-btn ${activeNavRoute === 'today' ? 'active' : ''}" data-route="today">
          ${renderIcon('activity')}
          <span>Today</span>
        </button>
        <button class="mobile-nav-btn ${activeNavRoute === 'timeline' ? 'active' : ''}" data-route="timeline">
          ${renderIcon('calendar')}
          <span>Timeline</span>
        </button>
        <button class="mobile-nav-btn ${activeNavRoute === 'sessions' ? 'active' : ''}" data-route="sessions">${renderIcon('activity')}<span>Sessions</span></button>
        <button class="mobile-nav-btn ${activeNavRoute === 'reports' ? 'active' : ''}" data-route="reports">
          ${renderIcon('file-text')}
          <span>Reports</span>
        </button>
      `;

      const mobileBtns = bottomNavEl.querySelectorAll('.mobile-nav-btn');
      mobileBtns.forEach((btn) => {
        btn.onclick = () => {
          const route = btn.dataset.route;
          if (route === 'today') {
            store.setState({ activeNavRoute: 'today' });
            window.scrollTo({ top: 0, behavior: 'auto' });
          } else if (route === 'timeline') {
            store.setState({ activeNavRoute: 'timeline' });
            const tl = document.getElementById('timelineRoot');
            if (tl) tl.scrollIntoView({ behavior: 'auto' });
          } else if (route === 'sessions') {
            store.setState({ activeNavRoute: 'sessions' });
          } else if (route === 'reports') {
            store.setState({ activeNavRoute: 'reports', isDrawerOpen: false });
            window.scrollTo({ top: 0, behavior: 'auto' });
          }
        };
      });
    }
  }

  store.subscribe(render);
}
