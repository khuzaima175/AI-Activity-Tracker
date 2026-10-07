/**
 * Linear-Grade Topbar, Sidebar, and Footer Status Bar.
 */

import { store, renderIcon, escapeHtml } from '../state.js';
import { fetchStatus, fetchTimeline, fetchAuditReport, triggerManualAudit } from '../api.js';
import { openAuditPreview } from './audit_preview.js';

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

            <button class="btn-ghost" id="auditNowTopBtn" ${isAuditing ? 'disabled' : ''} title="Force immediate Gemini focus audit">
              ${renderIcon(isAuditing ? 'refresh' : 'sparkles')}
              <span>${isAuditing ? 'Synthesizing...' : 'Audit now'}</span>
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
            store.setState({ isDrawerOpen: true });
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
                  isDrawerOpen: true,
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
          <a class="sidebar-nav-item ${activeNavRoute === 'settings' ? 'active' : ''}" data-route="settings">
            ${renderIcon('settings')}
            <span>Settings</span>
          </a>
        </div>

        <div class="sidebar-footer-links">
          <div class="sidebar-privacy-badge">
            ${renderIcon('lock')}
            <span>Local-first capture</span>
          </div>
        </div>
      `;

      // Sidebar item click listeners
      const items = sidebarEl.querySelectorAll('.sidebar-nav-item');
      items.forEach((item) => {
        item.onclick = (e) => {
          e.preventDefault();
          const route = item.dataset.route;
          if (route === 'today') {
            store.setState({ activeNavRoute: 'today' });
            window.scrollTo({ top: 0, behavior: 'smooth' });
          } else if (route === 'timeline') {
            store.setState({ activeNavRoute: 'timeline' });
            const tl = document.getElementById('timelineRoot');
            if (tl) tl.scrollIntoView({ behavior: 'smooth' });
          } else if (route === 'sessions') {
            store.setState({activeNavRoute:'sessions'});
          } else if (route === 'reports') {
            store.setState({ isDrawerOpen: true });
          } else if (route === 'settings') {
            store.setState({ isSettingsOpen: true });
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
        <button class="mobile-nav-btn ${activeNavRoute === 'settings' ? 'active' : ''}" data-route="settings">
          ${renderIcon('settings')}
          <span>Settings</span>
        </button>
      `;

      const mobileBtns = bottomNavEl.querySelectorAll('.mobile-nav-btn');
      mobileBtns.forEach((btn) => {
        btn.onclick = () => {
          const route = btn.dataset.route;
          if (route === 'today') {
            store.setState({ activeNavRoute: 'today' });
            window.scrollTo({ top: 0, behavior: 'smooth' });
          } else if (route === 'timeline') {
            store.setState({ activeNavRoute: 'timeline' });
            const tl = document.getElementById('timelineRoot');
            if (tl) tl.scrollIntoView({ behavior: 'smooth' });
          } else if (route === 'sessions') {
            store.setState({activeNavRoute:'sessions'});
          } else if (route === 'reports') {
            store.setState({ isDrawerOpen: true });
          } else if (route === 'settings') {
            store.setState({ isSettingsOpen: true });
          }
        };
      });
    }
  }

  store.subscribe(render);
}
