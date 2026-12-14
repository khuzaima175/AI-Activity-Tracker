/**
 * Linear-Grade Metrics, Cognitive Stability, Category Allocation, and Top Apps.
 */

import { store, getCategoryMeta, renderIcon, escapeHtml } from '../state.js';

/**
 * Generate a clean 60x20 SVG sparkline string from a 7-point numeric array.
 */
function createSparklineSvg(dataPoints, strokeColor = '#5E6AD2') {
  if (!dataPoints || dataPoints.length < 2) {
    return ''; // Missing history is not a trend.
  }
  const min = Math.min(...dataPoints);
  const max = Math.max(...dataPoints);
  const range = max - min || 1;
  const width = 60;
  const height = 20;
  const padding = 2;

  const points = dataPoints
    .map((val, idx) => {
      const x = (idx / (dataPoints.length - 1)) * width;
      const y = height - padding - ((val - min) / range) * (height - padding * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  return `
    <svg class="kpi-sparkline" viewBox="0 0 ${width} ${height}">
      <polyline points="${points}" stroke="${strokeColor}" />
    </svg>
  `;
}

/**
 * Generate 120-degree Radial Focus Gauge SVG.
 */
function createGaugeSvg(scoreRatio = 0.8, color = '#5E6AD2') {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const arcTotal = (120 / 360) * circumference;
  const offset = arcTotal * (1 - Math.min(Math.max(scoreRatio, 0), 1));

  return `
    <svg class="focus-gauge-svg" viewBox="0 0 96 96">
      <circle class="focus-gauge-bg" cx="48" cy="48" r="${radius}"
        stroke-dasharray="${arcTotal} ${circumference}"
        stroke-dashoffset="0" />
      <circle class="focus-gauge-arc" cx="48" cy="48" r="${radius}"
        stroke="${color}"
        stroke-dasharray="${arcTotal} ${circumference}"
        stroke-dashoffset="${offset}" />
    </svg>
  `;
}

export function initMetricsCards(heroContainer, focusContainer, categoryContainer, topAppsContainer) {
  let lastHeroHash = '';
  let lastFocusHash = '';
  let lastCategoryHash = '';
  let lastTopAppsHash = '';
  let lastSelectedDate = null;
  const expandedApps = new Set();
  let defaultExpandApplied = false;

  function normalizeAppKey(raw) {
    return String(raw || '').trim().toLowerCase().replace(/\.exe$/, '');
  }

  function render(state) {
    const { activeCategoryFilter, selectedDate } = state;
    const statusData = state.scopedStatusData || state.statusData;
    if (!statusData) return;
    heroContainer?.setAttribute('aria-busy', String(Boolean(state.isScopeLoading)));

    if (selectedDate !== lastSelectedDate) {
      lastSelectedDate = selectedDate;
      expandedApps.clear();
      defaultExpandApplied = false;
    }

    const cog = statusData.cognitive_flow || {};
    const categories = statusData.categories || [];
    const topApps = statusData.top_apps || [];

    const heroHash = JSON.stringify([
      statusData.date,
      statusData.total_formatted,
      statusData.sessions?.length || 0,
      statusData.active_work_formatted,
      statusData.work_percentage,
      statusData.afk_formatted,
      statusData.afk_percentage,
      statusData.gaming_formatted,
      activeCategoryFilter === 'Gaming',
    ]);

    const focusHash = JSON.stringify([
      cog.level,
      cog.total_switches,
      cog.flow_state_pct,
      cog.switches_per_10m,
      cog.balanced_pct,
      cog.thrashing_pct,
      cog.description,
      cog.longest_flow_detail,
      cog.longest_work_detail,
      cog.unified_dev_formatted,
      Math.floor((cog.editor_seconds || 0) / 60),
      state.focusScope,
    ]);

    const categoryHash = JSON.stringify([
      activeCategoryFilter,
      categories.map((c) => [c.category, c.formatted, c.percentage]),
    ]);

    const topAppsHash = JSON.stringify([
      selectedDate,
      topApps.map((a) => [
        a.name,
        a.formatted,
        a.minor_count,
        a.minor_duration_formatted,
        (a.primary_titles || []).map((pt) => [pt.title, pt.formatted]),
      ]),
    ]);

    // ------------------------------------------------------------------------
    // 1. Render KPI Row (4 Flat Stat Cards with Sparklines & Deltas)
    // ------------------------------------------------------------------------
    if (heroContainer && heroHash !== lastHeroHash) {
      lastHeroHash = heroHash;
      heroContainer.innerHTML = `
        <!-- Card 1: Tracked Span -->
        <div class="kpi-card">
          <div class="kpi-top-row">
            <span class="kpi-label">Tracked Time</span>
            <span class="kpi-icon">${renderIcon('activity')}</span>
          </div>
          <div class="kpi-mid-row">
            <span class="kpi-value">${statusData.total_formatted || '0h 00m'}</span>
          </div>
          <div class="kpi-bottom-row">
            <span>${statusData.sessions?.length || 0} sessions · ${statusData.date ? new Date(`${statusData.date}T12:00:00`).toLocaleDateString([], {month:'short',day:'numeric'}) : 'selected day'}</span>
            <span class="kpi-delta neutral">Excludes offline gaps</span>
          </div>
        </div>

        <!-- Card 2: Active Productive Work -->
        <div class="kpi-card has-kpi-bar" style="--kpi-pct: ${Math.min(1, Math.max(0, (statusData.work_percentage || 0) / 100)).toFixed(3)}; --kpi-bar-color: var(--cat-code);">
          <div class="kpi-top-row">
            <span class="kpi-label">Active Time</span>
            <span class="kpi-icon" style="color: var(--cat-code);">${renderIcon('code')}</span>
          </div>
          <div class="kpi-mid-row">
            <span class="kpi-value">${statusData.active_work_formatted || '0h 00m'}</span>
          </div>
          <div class="kpi-bottom-row">
            <span>${statusData.work_percentage}% of tracked span</span>
            <span class="kpi-delta neutral">Includes recreation</span>
          </div>
        </div>

        <!-- Card 3: Away & Breaks -->
        <div class="kpi-card has-kpi-bar" style="--kpi-pct: ${Math.min(1, Math.max(0, (statusData.afk_percentage || 0) / 100)).toFixed(3)}; --kpi-bar-color: var(--cat-rest);">
          <div class="kpi-top-row">
            <span class="kpi-label">Away &amp; Screen Breaks</span>
            <span class="kpi-icon" style="color: var(--cat-rest);">${renderIcon('coffee')}</span>
          </div>
          <div class="kpi-mid-row">
            <span class="kpi-value">${statusData.afk_formatted || '0h 00m'}</span>
          </div>
          <div class="kpi-bottom-row">
            <span>${statusData.afk_percentage}% of total span</span>
            <span class="kpi-delta neutral">Recorded AFK</span>
          </div>
        </div>

        <!-- Card 4: Gaming & Recreation -->
        <div class="kpi-card">
          <div class="kpi-top-row">
            <span class="kpi-label">Gaming &amp; Recreation</span>
            <span class="kpi-icon" style="color: var(--cat-game);">${renderIcon('gamepad')}</span>
          </div>
          <div class="kpi-mid-row">
            <span class="kpi-value">${statusData.gaming_formatted || '0m'}</span>
          </div>
          <div class="kpi-bottom-row">
            <span>Non-work sessions</span>
            <span class="kpi-delta neutral">Part of active time</span>
          </div>
        </div>
      `;
      const gamingCard=heroContainer.querySelectorAll('.kpi-card')[3];
      gamingCard.tabIndex=0;gamingCard.setAttribute('role','button');gamingCard.setAttribute('aria-label','Filter Gaming');
      gamingCard.onclick=()=>store.setState({activeCategoryFilter:store.getState().activeCategoryFilter==='Gaming'?null:'Gaming'});
      gamingCard.onkeydown=event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();gamingCard.click();}};
    }

    // ------------------------------------------------------------------------
    // 2. Render Focus & Cognitive Stability Card
    // ------------------------------------------------------------------------
    const focusSelectActive = focusContainer?.contains(document.activeElement) && document.activeElement?.tagName === 'SELECT';
    if (focusContainer && focusHash !== lastFocusHash && !focusSelectActive) {
      lastFocusHash = focusHash;
      let stateColor = 'var(--flow-balanced)';
      let stateBorder = 'rgba(70, 176, 154, 0.4)';
      let stateBg = 'rgba(70, 176, 154, 0.1)';
      const rawLevel = cog.level || 'Balanced Focus';
      const cleanLevel = rawLevel.replace(/[\u{1F300}-\u{1F9FF}]|[\u{2600}-\u{26FF}]|[\u{2700}-\u{27BF}]/gu, '').trim();
      let chipIcon = 'scale';
      if (cleanLevel.includes('Deep') || cleanLevel.includes('Flow')) {
        chipIcon = 'activity';
        stateColor = 'var(--accent)';
        stateBorder = 'var(--accent-border)';
        stateBg = 'var(--accent-soft)';
      } else if (cleanLevel.includes('Thrash') || cleanLevel.includes('Frag')) {
        chipIcon = 'zap-off';
        stateColor = 'var(--danger)';
        stateBorder = 'rgba(248, 81, 73, 0.4)';
        stateBg = 'rgba(248, 81, 73, 0.12)';
      }

      const coachHint = cog.description || 'Not enough activity to assess switching.';

      focusContainer.innerHTML = `
        <div class="panel-card" style="height: 100%;">
          <div class="panel-header">
            <div class="panel-title-group">
              <span class="panel-title">Focus &amp; Cognitive Stability</span>
            </div>
            <span class="panel-overline">${cog.total_switches || 0} total switches</span>
          </div>

          <div class="focus-card-body">
            <div class="focus-hero-row">
              <div class="focus-gauge-container">
                ${createGaugeSvg((cog.flow_state_pct || 0) / 100, stateColor)}
                <div class="focus-gauge-center">
                  <div class="focus-gauge-score" style="color: ${stateColor};">${cog.level === 'Insufficient data' ? '—' : `${cog.flow_state_pct || 0}%`}</div>
                  <div class="focus-gauge-caption">steady blocks</div>
                </div>
              </div>

              <div class="focus-velocity-box">
                <div class="focus-switches-num">${cog.switches_per_10m || '0.0'}</div>
                <div class="focus-switches-unit">switches / 10 min</div>
                <div class="focus-state-chip" style="color: ${stateColor}; border-color: ${stateBorder}; background-color: ${stateBg}; display: inline-flex; align-items: center; gap: 4px;">
                  ${renderIcon(chipIcon, 'focus-chip-icon', 'width: 13px; height: 13px;')}
                  <span>${cleanLevel}</span>
                </div>
              </div>
            </div>

            <div class="flow-distribution-section">
              <div class="flow-stacked-bar">
                <div class="flow-bar-seg flow" style="width: ${cog.flow_state_pct || 0}%;"></div>
                <div class="flow-bar-seg balanced" style="width: ${cog.balanced_pct || 0}%;"></div>
                <div class="flow-bar-seg thrash" style="width: ${cog.thrashing_pct || 0}%;"></div>
              </div>
              <div class="flow-legend-chips">
                <span class="flow-legend-item">
                  <span class="flow-legend-dot" style="background-color: var(--flow-deep);"></span>
                  Flow <span class="flow-legend-val">${cog.flow_state_pct || 0}%</span>
                </span>
                <span class="flow-legend-item">
                  <span class="flow-legend-dot" style="background-color: var(--flow-balanced);"></span>
                  Balanced <span class="flow-legend-val">${cog.balanced_pct || 0}%</span>
                </span>
                <span class="flow-legend-item">
                  <span class="flow-legend-dot" style="background-color: var(--flow-thrash);"></span>
                  Thrash <span class="flow-legend-val">${cog.thrashing_pct || 0}%</span>
                </span>
              </div>
            </div>

            <div class="focus-coach-box">
              ${renderIcon('sparkles')}
              <span>${escapeHtml(coachHint)}</span>
            </div>

            <div class="focus-kv-list">
              <div class="focus-kv-row">
                <span class="focus-kv-label">Longest focus <select id="focusScope" aria-label="Focus scope"><option value="work" ${state.focusScope === 'work' ? 'selected' : ''}>Work focus</option><option value="any" ${state.focusScope === 'any' ? 'selected' : ''}>Any focus</option></select></span>
                <span class="focus-kv-value">
                  ${escapeHtml(state.focusScope === 'any' ? cog.longest_flow_detail : cog.longest_work_detail)}
                </span>
              </div>
              <div class="focus-kv-row">
                <span class="focus-kv-label">Unified AI Dev Arc</span>
                <span class="focus-kv-value">
                  ${cog.unified_dev_formatted ? `${escapeHtml(cog.unified_dev_formatted)} dev/AI arc (includes brief interruptions)` : 'None logged yet'}
                </span>
              </div>
              <div class="focus-kv-row">
                <span class="focus-kv-label">Code &amp; Engineering time</span>
                <span class="focus-kv-value">${Math.floor((cog.editor_seconds || 0) / 60)}m across the day</span>
              </div>
            </div>
          </div>
        </div>
      `;
      focusContainer.querySelector('#focusScope').onchange = e => store.setState({ focusScope: e.target.value });
    }

    // ------------------------------------------------------------------------
    // 3. Render Real-Time Category Allocation Card
    // ------------------------------------------------------------------------
    if (categoryContainer && categoryHash !== lastCategoryHash) {
      lastCategoryHash = categoryHash;
      let catSegmentsHtml = '';
      let catLegendRowsHtml = '';

      categories.forEach((cat) => {
        const meta = getCategoryMeta(cat.category);
        const isActiveFilter = activeCategoryFilter === cat.category;

        catSegmentsHtml += `
          <div class="cat-stacked-seg"
               style="width: ${cat.percentage}%; background-color: ${meta.hex};"
               title="${cat.category}: ${cat.formatted} (${cat.percentage}%)"
               data-cat="${cat.category}"
               tabindex="0"
               role="button"
               aria-label="Filter timeline to ${cat.category}">
          </div>
        `;

        catLegendRowsHtml += `
          <div class="cat-legend-row ${isActiveFilter ? 'active-filter' : ''} ${activeCategoryFilter && !isActiveFilter ? 'filter-dimmed' : ''}"
               style="--bar-pct: ${Math.min(1, Math.max(0, (cat.percentage || 0) / 100)).toFixed(3)}; --bar-color: ${meta.hex};"
               data-cat="${cat.category}"
               tabindex="0"
               role="button"
               aria-pressed="${isActiveFilter ? 'true' : 'false'}"
               aria-label="Filter timeline to ${cat.category}, ${cat.formatted} (${cat.percentage}%)">
            <div class="cat-legend-left">
              <span class="cat-dot" style="background-color: ${meta.hex};"></span>
              <span class="cat-icon-svg" style="color: ${meta.hex};">${renderIcon(meta.icon)}</span>
              <span class="cat-legend-name">${cat.category}</span>
            </div>
            <div class="cat-legend-right">
              <span class="cat-legend-duration">${cat.formatted}</span>
              <span class="cat-legend-pct">${cat.percentage}%</span>
            </div>
          </div>
        `;
      });

      categoryContainer.innerHTML = `
        <div class="panel-card" id="categoryAllocationCard" style="height: 100%;">
          <div class="panel-header">
            <div class="panel-title-group">
              <span class="panel-title">Category Allocation</span>
            </div>
            ${activeCategoryFilter ? `
              <button class="cat-filter-clear-badge" id="catFilterClearBtn" type="button" title="Click to clear filter (${activeCategoryFilter})" aria-label="Clear filter">
                <span>Filter: ${activeCategoryFilter}</span>
                <span class="filter-badge-x">✕</span>
              </button>
            ` : `
              <span class="panel-overline">Click to filter timeline</span>
            `}
          </div>

          <div class="cat-stacked-bar-container">
            ${catSegmentsHtml}
          </div>

          <div class="cat-legend-table">
            ${catLegendRowsHtml || '<div style="color: var(--text-3); font-size: 12px; padding: 12px 0;">No category allocation logged yet.</div>'}
          </div>
        </div>
      `;

      // Bind Click-to-Filter and Keyboard A11y
      const catCard = categoryContainer.querySelector('#categoryAllocationCard');
      if (catCard) {
        const catClearBtn = catCard.querySelector('#catFilterClearBtn');
        if (catClearBtn) {
          catClearBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            store.setState({ activeCategoryFilter: null });
          });
        }

        const toggleFilter = (target) => {
          if (target.closest('#catFilterClearBtn')) return;
          const row = target.closest('.cat-legend-row, .cat-stacked-seg');
          if (row) {
            const catName = row.dataset.cat;
            const currentFilter = store.getState().activeCategoryFilter;
            const newFilter = currentFilter === catName ? null : catName;
            store.setState({ activeCategoryFilter: newFilter });
          }
        };

        catCard.addEventListener('click', (e) => {
          toggleFilter(e.target);
        });

        catCard.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            const focusable = e.target.closest('.cat-legend-row, .cat-stacked-seg');
            if (focusable) {
              e.preventDefault();
              toggleFilter(focusable);
            }
          }
        });
      }
    }

    // ------------------------------------------------------------------------
    // 4. Render Top Applications Accordion Card
    // ------------------------------------------------------------------------
    if (topAppsContainer && topAppsHash !== lastTopAppsHash) {
      lastTopAppsHash = topAppsHash;

      if (!defaultExpandApplied && topApps.length > 0) {
        expandedApps.add(normalizeAppKey(topApps[0].name));
        defaultExpandApplied = true;
      }

      const prevScrollEl = topAppsContainer.querySelector('.top-apps-scroll-wrapper');
      const prevScrollTop = prevScrollEl ? prevScrollEl.scrollTop : 0;

      const APP_NAMES = {
        chrome: 'Google Chrome',
        factorio: 'Factorio',
        'antigravity ide': 'Antigravity IDE',
        vlc: 'VLC Media Player',
        windowsterminal: 'Windows Terminal',
        utorrent: 'µTorrent',
        'youtube-music-desktop-app': 'YouTube Music',
        foobar2000: 'foobar2000',
        epicgameslauncher: 'Epic Games Launcher',
        peace: 'Peace Equalizer',
        rainmeter: 'Rainmeter',
        code: 'Visual Studio Code',
        msedge: 'Microsoft Edge',
      };

      function formatAppName(raw) {
        if (!raw) return 'Unknown App';
        const clean = raw.toLowerCase().replace(/\.exe$/, '');
        return APP_NAMES[clean] || raw.replace(/\.exe$/, '');
      }

      let appCardsHtml = '';
      const maxAppSec = Math.max(1, ...topApps.map((a) => a.duration_seconds || 0));

      topApps.forEach((app) => {
        const appKey = normalizeAppKey(app.name);
        const isExpanded = expandedApps.has(appKey);
        const displayName = formatAppName(app.name);
        const initial = displayName.charAt(0).toUpperCase();
        const sharePct = Math.min(1, Math.max(0.03, (app.duration_seconds || 0) / maxAppSec)).toFixed(3);

        let childRowsHtml = '';
        if (app.primary_titles) {
          // Show up to 4 most significant sessions to prevent vertical sprawl
          const displayTitles = app.primary_titles.slice(0, 4);
          displayTitles.forEach((pt) => {
            childRowsHtml += `
              <div class="app-child-row">
                <span class="app-child-title" title="${escapeHtml(pt.title)}">${escapeHtml(pt.title || 'Untitled Session')}</span>
                <span class="app-child-dur">${pt.formatted}</span>
              </div>
            `;
          });
          if (app.primary_titles.length > 4) {
            const extra = app.primary_titles.length - 4;
            childRowsHtml += `
              <div style="font-size: 11px; color: var(--text-3); padding: 2px 8px;">
                + ${extra} additional notable session${extra > 1 ? 's' : ''}
              </div>
            `;
          }
        }

        if (app.minor_count > 0) {
          childRowsHtml += `
            <div class="app-quick-glance-note">
              ${renderIcon('activity')}
              <span>+ ${app.minor_count} quick glance tab${app.minor_count > 1 ? 's' : ''} (&lt; 1m each, ${app.minor_duration_formatted} total)</span>
            </div>
          `;
        }

        appCardsHtml += `
          <div class="app-accordion-card ${isExpanded ? 'expanded' : ''}" data-app-key="${escapeHtml(appKey)}">
            <div class="app-accordion-header" style="--share-pct: ${sharePct};" role="button" tabindex="0" aria-expanded="${isExpanded ? 'true' : 'false'}">
              <div class="app-accordion-brand">
                <div class="app-avatar-box">${initial}</div>
                <span class="app-accordion-name">${escapeHtml(displayName)}</span>
              </div>
              <div class="app-accordion-right">
                <span class="app-accordion-total">${app.formatted}</span>
                <span class="app-accordion-chevron">${renderIcon('chevron-right')}</span>
              </div>
            </div>
            <div class="app-accordion-body">
              ${childRowsHtml || '<div style="font-size: 11px; color: var(--text-3); padding: 4px 8px;">No sub-session details recorded.</div>'}
            </div>
          </div>
        `;
      });

      topAppsContainer.innerHTML = `
        <div class="panel-card top-apps-card-wrapper">
          <div class="panel-header">
            <div class="panel-title-group">
              <span class="panel-title">Top Applications</span>
              <span class="stat-badge" style="background: var(--bg-2); border: 1px solid var(--border-1); padding: 2px 8px; border-radius: var(--r-full); font-size: 11px; font-variant-numeric: tabular-nums;">
                ${topApps.length} active apps
              </span>
            </div>
            <span class="panel-overline">Click app to expand</span>
          </div>

          <div class="top-apps-scroll-wrapper">
            <div class="top-apps-grid" id="topAppsGrid">
              ${appCardsHtml || '<div style="color: var(--text-3); font-size: 12px; padding: 20px 0;">No active applications recorded today.</div>'}
            </div>
          </div>
        </div>
      `;

      const newScrollEl = topAppsContainer.querySelector('.top-apps-scroll-wrapper');
      if (newScrollEl && prevScrollTop > 0) {
        newScrollEl.scrollTop = prevScrollTop;
      }

      const appsGrid = topAppsContainer.querySelector('#topAppsGrid');
      if (appsGrid) {
        const toggleAppCard = (header) => {
          const card = header.closest('.app-accordion-card');
          if (!card) return;
          const appKey = card.dataset.appKey;
          const nowExpanded = card.classList.toggle('expanded');
          header.setAttribute('aria-expanded', nowExpanded ? 'true' : 'false');
          if (appKey) {
            if (nowExpanded) {
              expandedApps.add(appKey);
            } else {
              expandedApps.delete(appKey);
            }
          }
        };

        appsGrid.addEventListener('click', (e) => {
          const header = e.target.closest('.app-accordion-header');
          if (header) {
            toggleAppCard(header);
          }
        });

        appsGrid.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            const header = e.target.closest('.app-accordion-header');
            if (header) {
              e.preventDefault();
              toggleAppCard(header);
            }
          }
        });
      }
    }
  }

  store.subscribe(render);
}
