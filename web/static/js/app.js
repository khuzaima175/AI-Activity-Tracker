/**
 * Main application bootstrap and SSE event coordinator.
 */

import { fetchAvailableDates, fetchStatus, fetchTimeline, fetchAuditReport, subscribeSSE } from './api.js';
import { store } from './state.js';
import { initNavBar } from './components/nav_bar.js';
import { initMetricsCards } from './components/metrics_card.js';
import { initTimelineStream } from './components/timeline_stream.js';
import { initAuditViewer } from './components/audit_viewer.js';

document.addEventListener('DOMContentLoaded', async () => {
  // 1. Mount Components
  initNavBar(document.getElementById('navBarRoot'));
  initMetricsCards(
    document.getElementById('heroStatsRoot'),
    document.getElementById('leftColumnRoot')
  );
  initTimelineStream(document.getElementById('rightColumnRoot'));
  initAuditViewer(document.getElementById('drawerRoot'));

  // 2. Initial Data Loading
  try {
    const [dates, status, timeline, audit] = await Promise.all([
      fetchAvailableDates().catch(() => ['today']),
      fetchStatus().catch(() => null),
      fetchTimeline('today').catch(() => null),
      fetchAuditReport('today').catch(() => null),
    ]);

    store.setState({
      availableDates: dates,
      statusData: status,
      timelineData: timeline,
      auditReport: audit,
    });
  } catch (err) {
    console.error('[App] Initial data load error:', err);
  }

  // 3. Connect Live SSE Stream
  subscribeSSE(
    (payload) => {
      if (!payload) return;

      if (payload.type === 'init' && payload.status) {
        store.setState({ statusData: payload.status });
      } else if (payload.type === 'tick') {
        const current = store.getState().statusData;
        if (current) {
          // If server sent updated full status payload with the tick
          if (payload.status) {
            store.setState({ statusData: payload.status });
          } else {
            // Incremental tick update
            const updated = { ...current };
            const proc = payload.process || 'System';
            const title = payload.title || '';
            const isAfk = Boolean(payload.is_afk);

            updated.active_window = {
              process: proc,
              title: title,
              is_afk: isAfk,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
            };
            store.setState({ statusData: updated });
          }
        }

        // Periodically refresh timeline when on today's view
        if (store.getState().selectedDate === 'today' && Math.random() < 0.25) {
          fetchTimeline('today')
            .then((tl) => store.setState({ timelineData: tl }))
            .catch(() => {});
        }
      }
    },
    (connectionState) => {
      store.setState({ connectionState });
    }
  );
});
