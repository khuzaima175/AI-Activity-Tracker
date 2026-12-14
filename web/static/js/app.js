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
import { initSessionsViewer } from './components/computer_sessions.js';
import { initGoalsViewer } from './components/daily_goals.js';
import { initAppearance } from './components/appearance.js';
import { initCommandPalette } from './components/command_palette.js';

document.addEventListener('DOMContentLoaded', async () => {
  initAppearance();
  initCommandPalette();
  let scopeKey = '', scopeRequest = 0, scopeTimer;
  function refreshScope() {
    const state = store.getState();
    const scope = {start:state.activeTimeRange?.start, end:state.activeTimeRange?.end,
      category:state.activeCategoryFilter, app:state.activeAppFilter};
    const request = ++scopeRequest;
    if (!Object.values(scope).some(Boolean)) {
      store.setState({scopedStatusData:null,scopedTimelineData:null,isScopeLoading:false});
      return;
    }
    store.setState({isScopeLoading:true});
    Promise.all([fetchStatus(state.selectedDate,scope),fetchTimeline(state.selectedDate,scope)])
      .then(([status,timeline]) => {
        if (request === scopeRequest) store.setState({scopedStatusData:status,scopedTimelineData:timeline,isScopeLoading:false});
      }).catch(() => { if (request === scopeRequest) {store.setState({isScopeLoading:false});store.showToast('Could not load the selected range','warn');} });
  }
  store.subscribe(state => {
    const key = JSON.stringify([state.selectedDate,state.activeTimeRange,state.activeCategoryFilter,state.activeAppFilter,state.dataRevision]);
    if (key !== scopeKey) {
      scopeKey = key;
      ++scopeRequest; // invalidate requests immediately, before the debounce
      clearTimeout(scopeTimer);
      scopeTimer = setTimeout(refreshScope,150);
    }
  });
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
  initSessionsViewer(document.getElementById('currentSessionRoot'),document.getElementById('sessionsPageRoot'));
  initGoalsViewer(document.getElementById('goalsRoot'));
  initTimelineStream(document.getElementById('timelineRoot'));
  initAuditViewer(document.getElementById('drawerRoot'), document.getElementById('reportsPageRoot'));
  initSettingsViewer(document.getElementById('settingsDrawerRoot'));
  store.subscribe(state=>{
    const route = state.activeNavRoute;
    const isSessions = route === 'sessions';
    const isReports = route === 'reports';
    document.documentElement.dataset.view = isReports ? 'reports' : isSessions ? 'sessions' : 'dashboard';
    document.getElementById('dashboardSections').hidden = isSessions || isReports;
    document.getElementById('sessionsPageRoot').hidden = !isSessions;
    document.getElementById('reportsPageRoot').hidden = !isReports;
    document.getElementById('kpiCardsRoot').hidden = isSessions || isReports;
  });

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
      liveStatusData: status,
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

  // 5. Connect SSE Live Stream with Debounced rAF Batching + Background-Tab Zero-Work Guard
  let tickPending = false;
  let latestPayload = null;
  let timelineTickCounter = 0;
  let lastTickWindowKey = '';
  let pendingBackgroundSync = false;

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && pendingBackgroundSync) {
      pendingBackgroundSync = false;
      const { selectedDate, activeNavRoute } = store.getState();
      const jobs = [
        fetchStatus(selectedDate).catch(() => null),
        fetchTimeline(selectedDate).catch(() => null),
      ];
      if (activeNavRoute === 'reports') {
        jobs.push(fetchAuditReport(selectedDate).catch(() => null));
      }
      Promise.all(jobs).then(([status, timeline, audit]) => {
        const patch = {};
        if (status) {
          patch.statusData = status;
          if (selectedDate === 'today') patch.liveStatusData = status;
        }
        if (timeline) patch.timelineData = timeline;
        if (audit) patch.auditReport = audit;
        if (Object.keys(patch).length > 0) store.setState(patch);
      });
    }
  });

  subscribeSSE(
    (payload) => {
      if (!payload) return;
      if (document.hidden) {
        pendingBackgroundSync = true;
        return;
      }

      const { selectedDate } = store.getState();
      if(payload.status)store.setState({liveStatusData:payload.status});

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

            const tickWinKey = `${latestPayload.process || ''}\0${latestPayload.title || ''}\0${Boolean(latestPayload.is_afk)}`;
            const windowSwitched = tickWinKey !== lastTickWindowKey;
            lastTickWindowKey = tickWinKey;
            timelineTickCounter += 1;
            const shouldRefreshTimeline = windowSwitched || timelineTickCounter >= 15;
            if (shouldRefreshTimeline) {
              timelineTickCounter = 0;
            }

            const current = store.getState().statusData;
            if (current) {
              if (latestPayload.status) {
                store.setState({ statusData: latestPayload.status });
                if (shouldRefreshTimeline && (store.getState().activeTimeRange || store.getState().activeCategoryFilter || store.getState().activeAppFilter)) {
                  refreshScope();
                }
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

            // Periodically refresh timeline on today's view (every ~15 ticks or on active window switch)
            if (shouldRefreshTimeline && store.getState().selectedDate === 'today') {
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
      if (!document.hidden) {
        store.setState({ connectionState });
      }
    }
  );
});
