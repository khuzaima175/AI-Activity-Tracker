/**
 * Navigation and Header Controls component.
 */

import { store } from '../state.js';
import { fetchTimeline, fetchAuditReport, triggerManualAudit } from '../api.js';

export function initNavBar(containerEl) {
  if (!containerEl) return;

  function render(state) {
    const { selectedDate, availableDates, connectionState, isAuditing, auditReport } = state;

    let dateOptions = `<option value="today" ${selectedDate === 'today' ? 'selected' : ''}>Today (Live)</option>`;
    for (const d of availableDates) {
      if (d !== 'today') {
        dateOptions += `<option value="${d}" ${selectedDate === d ? 'selected' : ''}>${d}</option>`;
      }
    }

    const connText = connectionState === 'connected' ? 'LIVE 5s' : (connectionState === 'connecting' ? 'CONNECTING...' : 'OFFLINE');
    const connClass = connectionState;

    const hasReport = auditReport && auditReport.exists;
    const scoreText = hasReport && auditReport.focus_score !== 'N/A' ? ` (${auditReport.focus_score}/10)` : '';

    containerEl.innerHTML = `
      <div class="brand-section">
        <span class="brand-icon">🤖</span>
        <div>
          <h1 class="brand-title">The Silent AI Daily Auditor</h1>
          <div class="brand-subtitle">Executive Focus &amp; Life Chronicle</div>
        </div>
      </div>

      <div class="header-controls">
        <div class="connection-badge ${connClass}" title="Server-Sent Events connection state">
          <span class="pulse-dot"></span>
          <span>${connText}</span>
        </div>

        <select class="date-picker-select" id="dateSelect" aria-label="Select Date">
          ${dateOptions}
        </select>

        <button class="btn btn-secondary" id="viewReportBtn" title="View Executive Daily Chronicle markdown report">
          <span>📔</span>
          <span>${hasReport ? `Report${scoreText}` : 'View Report'}</span>
        </button>

        <button class="btn btn-primary" id="auditNowBtn" ${isAuditing ? 'disabled' : ''} title="Force immediate Gemini focus audit and email dispatch">
          <span>${isAuditing ? '⏳' : '⚡'}</span>
          <span>${isAuditing ? 'Auditing...' : 'Audit Now'}</span>
        </button>
      </div>
    `;

    // Bind event listeners
    const dateSelect = containerEl.querySelector('#dateSelect');
    if (dateSelect) {
      dateSelect.onchange = async (e) => {
        const newDate = e.target.value;
        store.setState({ selectedDate: newDate });
        try {
          const [timeline, audit] = await Promise.all([
            fetchTimeline(newDate),
            fetchAuditReport(newDate),
          ]);
          store.setState({ timelineData: timeline, auditReport: audit });
        } catch (err) {
          console.error('[NavBar] Error switching date:', err);
        }
      };
    }

    const viewReportBtn = containerEl.querySelector('#viewReportBtn');
    if (viewReportBtn) {
      viewReportBtn.onclick = () => {
        store.setState({ isDrawerOpen: true });
      };
    }

    const auditNowBtn = containerEl.querySelector('#auditNowBtn');
    if (auditNowBtn) {
      auditNowBtn.onclick = async () => {
        if (store.getState().isAuditing) return;
        store.setState({ isAuditing: true });
        try {
          const res = await triggerManualAudit();
          // Update report in store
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
          }
        } catch (err) {
          alert(`Audit failed: ${err.message}`);
        } finally {
          store.setState({ isAuditing: false });
        }
      };
    }
  }

  store.subscribe(render);
}
