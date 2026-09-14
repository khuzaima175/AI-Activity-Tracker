/**
 * Main application bootstrap coordinator.
 * Choreographs component mounting, data fetching, Lucide sprite inlining,
 * and debounced SSE live updates.
 */

import { fetchAvailableDates, fetchStatus, fetchTimeline, fetchAuditReport, subscribeSSE } from './api.js';
import { store } from './state.js';
import { initNavBar } from './components/nav_bar.js';
import { initMetricsCards } from './components/metrics_card.js';
import { initDayRibbon } from './components/day_ribbon.js';
import { initTimelineStream } from './components/timeline_stream.js';
import { initAuditViewer } from './components/audit_viewer.js';
import { initSettingsViewer } from './components/settings_viewer.js';

document.addEventListener('DOMContentLoaded', async () => {
  // 1. Inlining SVG sprite into #svgSpriteContainer for zero-flicker icon rendering
  try {
    const spriteResp = await fetch('/static/icons.svg');
    if (spriteResp.ok) {
      const spriteText = await spriteResp.text();
      const spriteContainer = document.getElementById('svgSpriteContainer');
      if (spriteContainer) {
        spriteContainer.innerHTML = spriteText;
      }
    }
  } catch (err) {
    console.warn('[App] External sprite inlining fallback:', err);
  }

  // 2. Mount All UI Components
  initNavBar(
    document.getElementById('navBarRoot'),
    document.getElementById('sideBarRoot'),
    document.getElementById('statusBarRoot'),
    document.getElementById('toastRoot'),
    document.getElementById('bottomNavRoot')
  );

  initMetricsCards(
    document.getElementById('kpiCardsRoot'),
    document.getElementById('focusCardRoot'),
    document.getElementById('categoryCardRoot'),
    document.getElementById('topAppsRoot')
  );

  initDayRibbon(document.getElementById('dayRibbonRoot'));
  initTimelineStream(document.getElementById('timelineRoot'));
  initAuditViewer(document.getElementById('drawerRoot'));
  initSettingsViewer(document.getElementById('settingsDrawerRoot'));

  // 3. Initial Data Loading (Parallelized)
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
    store.showToast('Error connecting to local tracker daemon', 'warn');
  }

  // 4. Throttled Screen Reader Live Announcer
  let lastAnnounceTime = 0;
  function announceActiveWindow(proc) {
    const now = Date.now();
    if (now - lastAnnounceTime > 60000) {
      const srEl = document.getElementById('srLiveAnnouncer');
      if (srEl) {
        srEl.textContent = `Active application: ${proc}`;
      }
      lastAnnounceTime = now;
    }
  }

  // 5. Connect SSE Live Stream with Debounced rAF Batching
  let tickPending = false;
  let latestPayload = null;

  subscribeSSE(
    (payload) => {
      if (!payload) return;

      const { selectedDate } = store.getState();

      if (payload.type === 'init' && payload.status) {
        if (selectedDate === 'today') {
          store.setState({ statusData: payload.status });
        }
      } else if (payload.type === 'tick') {
        if (selectedDate !== 'today') {
          return;
        }

        latestPayload = payload;

        if (payload.process) {
          announceActiveWindow(payload.process);
        }

        if (!tickPending) {
          tickPending = true;
          requestAnimationFrame(() => {
            tickPending = false;
            if (!latestPayload) return;

            const current = store.getState().statusData;
            if (current) {
              if (latestPayload.status) {
                store.setState({ statusData: latestPayload.status });
              } else {
                const updated = { ...current };
                const proc = latestPayload.process || 'System';
                const title = latestPayload.title || '';
                const isAfk = Boolean(latestPayload.is_afk);

                updated.active_window = {
                  process: proc,
                  title: title,
                  is_afk: isAfk,
                  timestamp: new Date().toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                    second: '2-digit',
                  }),
                };
                store.setState({ statusData: updated });
              }
            }

            // Periodically refresh timeline on today's view (every ~15 ticks)
            if (store.getState().selectedDate === 'today' && Math.random() < 0.1) {
              fetchTimeline('today')
                .then((tl) => {
                  if (tl) store.setState({ timelineData: tl });
                })
                .catch(() => {});
            }
          });
        }
      }
    },
    (connectionState) => {
      store.setState({ connectionState });
    }
  );
});
