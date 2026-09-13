/**
 * Metrics and Cognitive Flow components.
 */

import { store } from '../state.js';

const CATEGORY_ICONS = {
  'Code & Engineering': '💻',
  'Gaming': '🎮',
  'Media & Streaming': '📺',
  'Browsing & Research': '🌐',
  'Offline / Rest': '☕',
  'Utilities & Downloads': '⚙️',
  'Other / Apps': '📱',
};

const CATEGORY_COLORS = {
  'Code & Engineering': '#38BDF8',
  'Gaming': '#A855F7',
  'Media & Streaming': '#F59E0B',
  'Browsing & Research': '#3B82F6',
  'Offline / Rest': '#64748B',
  'Utilities & Downloads': '#10B981',
  'Other / Apps': '#94A3B8',
};

export function initMetricsCards(heroContainer, leftColumnContainer) {
  function render(state) {
    const { statusData } = state;
    if (!statusData) return;

    // 1. Render Hero Stat Cards
    if (heroContainer) {
      heroContainer.innerHTML = `
        <div class="stat-card" style="--card-accent: var(--accent-cyan);">
          <div class="stat-label">
            <span>Total Tracked Span</span>
            <span>🕒</span>
          </div>
          <div class="stat-value">${statusData.total_formatted}</div>
        </div>

        <div class="stat-card" style="--card-accent: var(--accent-emerald);">
          <div class="stat-label">
            <span>Active Productive Work</span>
            <span class="stat-badge">${statusData.work_percentage}%</span>
          </div>
          <div class="stat-value" style="color: #34D399;">${statusData.active_work_formatted}</div>
        </div>

        <div class="stat-card" style="--card-accent: #64748B;">
          <div class="stat-label">
            <span>Away / Screen Breaks</span>
            <span class="stat-badge">${statusData.afk_percentage}%</span>
          </div>
          <div class="stat-value" style="color: #94A3B8;">${statusData.afk_formatted}</div>
        </div>

        <div class="stat-card" style="--card-accent: var(--accent-purple);">
          <div class="stat-label">
            <span>Gaming &amp; Recreation</span>
            <span>🎮</span>
          </div>
          <div class="stat-value" style="color: #C084FC;">${statusData.gaming_formatted}</div>
        </div>
      `;
    }

    // 2. Render Left Column Sections
    if (leftColumnContainer) {
      const activeWin = statusData.active_window;
      const cog = statusData.cognitive_flow;

      // Active Window Banner
      let activeBannerHtml = '';
      if (activeWin) {
        const procName = activeWin.process.toLowerCase().endsWith('.exe') ? activeWin.process.slice(0, -4) : activeWin.process;
        activeBannerHtml = `
          <div class="active-window-card">
            <div class="active-window-info">
              <div class="active-pulse-ring">
                <div class="ring"></div>
                <div class="core-dot"></div>
              </div>
              <div class="active-details">
                <div class="active-app-tag">${procName} • Active Foreground</div>
                <div class="active-window-title" title="${activeWin.title}">${activeWin.title || 'Untitled Window'}</div>
              </div>
            </div>
            <span class="stat-badge" style="font-family: var(--font-mono); font-size: 0.75rem;">${activeWin.timestamp}</span>
          </div>
        `;
      }

      // Cognitive Stability Card
      const cogHtml = `
        <div class="card-section">
          <div class="section-header">
            <div class="section-title">
              <span class="icon">⚡</span>
              <span>Attention Flow &amp; Cognitive Stability</span>
            </div>
            <span class="stat-badge" style="color: var(--accent-cyan); font-family: var(--font-mono);">${cog.total_switches} switches</span>
          </div>

          <div class="flow-state-banner">
            <div>
              <div class="flow-badge-large">${cog.level}</div>
              <div style="font-size: 0.78rem; color: var(--text-secondary); margin-top: 3px;">${cog.description}</div>
            </div>
            <div style="text-align: right;">
              <div class="flow-velocity-val">${cog.switches_per_10m}</div>
              <div class="flow-velocity-unit">switches / 10m</div>
            </div>
          </div>

          <div class="distribution-bar-wrapper">
            <div class="distribution-bar-labels">
              <span>🌊 Flow: ${cog.flow_state_pct}%</span>
              <span>⚖️ Balanced: ${cog.balanced_pct}%</span>
              <span>⚡ Thrashing: ${cog.thrashing_pct}%</span>
            </div>
            <div class="segmented-progress-bar">
              <div class="progress-segment segment-flow" style="width: ${cog.flow_state_pct}%;"></div>
              <div class="progress-segment segment-balanced" style="width: ${cog.balanced_pct}%;"></div>
              <div class="progress-segment segment-thrash" style="width: ${cog.thrashing_pct}%;"></div>
            </div>
          </div>

          <div class="cognitive-card-grid">
            <div class="flow-subcard">
              <div class="flow-subcard-title">Longest Focus Block</div>
              <div class="flow-subcard-val" title="${cog.longest_flow_detail}">${cog.longest_flow_detail}</div>
            </div>

            <div class="flow-subcard">
              <div class="flow-subcard-title">Unified AI Dev Arc</div>
              <div class="flow-subcard-val">${cog.unified_dev_formatted ? `${cog.unified_dev_formatted} ${cog.unified_dev_span || ''}` : 'None logged yet'}</div>
            </div>
          </div>
        </div>
      `;

      // Category Allocation
      let catRowsHtml = '';
      for (const cat of statusData.categories) {
        const icon = CATEGORY_ICONS[cat.category] || '📁';
        const color = CATEGORY_COLORS[cat.category] || '#38BDF8';
        catRowsHtml += `
          <div class="category-row">
            <div class="category-meta">
              <span class="category-name">${icon} ${cat.category}</span>
              <span class="category-time">${cat.formatted} (${cat.percentage}%)</span>
            </div>
            <div class="category-bar-track">
              <div class="category-bar-fill" style="width: ${cat.percentage}%; background-color: ${color};"></div>
            </div>
          </div>
        `;
      }

      const categoriesHtml = `
        <div class="card-section">
          <div class="section-header">
            <div class="section-title">
              <span class="icon">📈</span>
              <span>Real-Time Category Allocation</span>
            </div>
          </div>
          <div class="category-list">
            ${catRowsHtml || '<div style="color: var(--text-muted); font-size: 0.85rem;">No category data yet.</div>'}
          </div>
        </div>
      `;

      // Top Applications
      let topAppsHtml = '';
      for (const app of statusData.top_apps) {
        let titlesHtml = '';
        for (const pt of app.primary_titles) {
          titlesHtml += `
            <div class="app-title-entry">
              <span class="app-title-text" title="${pt.title}">${pt.title}</span>
              <span style="font-family: var(--font-mono); font-size: 0.75rem;">${pt.formatted}</span>
            </div>
          `;
        }
        if (app.minor_count > 0) {
          titlesHtml += `
            <div class="glanced-tabs-pill">
              + ${app.minor_count} quick glance tab${app.minor_count > 1 ? 's' : ''} (&lt; 1m each, ${app.minor_duration_formatted} total)
            </div>
          `;
        }

        topAppsHtml += `
          <div class="top-app-item">
            <div class="top-app-header">
              <span>${app.name}</span>
              <span style="font-family: var(--font-mono); color: var(--accent-cyan);">${app.formatted}</span>
            </div>
            <div class="app-titles-list">
              ${titlesHtml}
            </div>
          </div>
        `;
      }

      const appsSectionHtml = `
        <div class="card-section">
          <div class="section-header">
            <div class="section-title">
              <span class="icon">📱</span>
              <span>Top Applications &amp; Notable Sessions</span>
            </div>
          </div>
          <div style="display: flex; flex-direction: column; gap: var(--space-sm);">
            ${topAppsHtml || '<div style="color: var(--text-muted); font-size: 0.85rem;">No active application metrics yet.</div>'}
          </div>
        </div>
      `;

      leftColumnContainer.innerHTML = `
        ${activeBannerHtml}
        ${cogHtml}
        ${categoriesHtml}
        ${appsSectionHtml}
      `;
    }
  }

  store.subscribe(render);
}
