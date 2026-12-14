/**
 * Virtualized Chronological Timeline Stream Component
 * Linear-grade density, 40-row chunking via IntersectionObserver, category filtering,
 * 2px color rails, interactive popover, and SSE live highlight animation.
 */

import { store, getCategoryMeta, renderIcon, formatTime12h, escapeHtml } from '../state.js';
import { openCorrection } from './correction_editor.js';

const CHUNK_SIZE = 40;

export function initTimelineStream(containerEl) {
  if (!containerEl) return;

  // Popover element
  let popoverEl = document.getElementById('popoverRoot');
  if (!popoverEl) {
    popoverEl = document.createElement('div');
    popoverEl.id = 'popoverRoot';
    document.body.appendChild(popoverEl);
  }

  let visibleCount = CHUNK_SIZE;
  let observer = null;
  let flattenedRows = [];
  let lastTimelineHash = '';
  let lastActiveFilter = null;
  let lastActiveAppFilter = null;
  let lastTimelineDensity = null;
  let lastSelectedDate = null;
  let lastRange = null;
  let isJumping = false;
  let hasAutoJumpedToday = false;

  function closePopover() {
    popoverEl.innerHTML = '';
  }

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.timeline-row') && !e.target.closest('.popover-menu')) {
      closePopover();
    }
  });

  function render(state, force = false) {
    const { activeCategoryFilter, activeAppFilter, timelineDensity, selectedDate } = state;
    const timelineData = state.scopedTimelineData || state.timelineData;
    const timelineHash = timelineData ? JSON.stringify(timelineData) : '';

    // Check if relevant timeline state actually changed (avoids 1s tick destruction)
    if (!force &&
        timelineHash === lastTimelineHash &&
        activeCategoryFilter === lastActiveFilter &&
        activeAppFilter === lastActiveAppFilter &&
        timelineDensity === lastTimelineDensity &&
        selectedDate === lastSelectedDate && state.activeTimeRange === lastRange) {
      return;
    }

    if (selectedDate !== lastSelectedDate) {
      visibleCount = CHUNK_SIZE;
      if (selectedDate !== 'today') {
        hasAutoJumpedToday = false;
      }
    }

    lastTimelineHash = timelineHash;
    lastActiveFilter = activeCategoryFilter;
    lastActiveAppFilter = activeAppFilter;
    lastTimelineDensity = timelineDensity;
    lastSelectedDate = selectedDate;
    lastRange = state.activeTimeRange;

    if (!timelineData) {
      containerEl.innerHTML = `
        <div class="panel-card">
          <div class="panel-header">
            <div class="panel-title-group">
              <span class="panel-title">Timeline</span>
            </div>
          </div>
          <div style="color: var(--text-3); font-size: 12px; padding: 40px 0; text-align: center;">
            Loading chronological events...
          </div>
        </div>
      `;
      return;
    }

    // Flatten all items across phases
    const allItems = [];
    if (timelineData.phases) {
      for (const phase of timelineData.phases) {
        if (phase.items) {
          for (const item of phase.items) {
            allItems.push({
              ...item,
              phase_name: phase.phase_name,
            });
          }
        }
      }
    }

    // Apply category and app filter if active
    let filteredItems = allItems;
    if (activeCategoryFilter) {
      filteredItems = filteredItems.filter((i) => i.category === activeCategoryFilter);
    }
    if (activeAppFilter) {
      filteredItems = filteredItems.filter((i) => (i.process || '').toLowerCase() === activeAppFilter.toLowerCase());
    }
    flattenedRows = filteredItems;

    const isToday = !selectedDate || selectedDate === 'today';
    const shouldInitialJump = isToday && !hasAutoJumpedToday && timelineData && filteredItems.length > 0;
    if (shouldInitialJump) {
      hasAutoJumpedToday = true;
      visibleCount = filteredItems.length;
    } else if (!isToday) {
      visibleCount = filteredItems.length;
    }

    // Reset pagination chunk on filter or date change
    const visibleItems = filteredItems.slice(0, visibleCount);

    // Build Rows HTML
    let currentPhase = null;
    let listHtml = '';

    visibleItems.forEach((item, idx) => {
      // Phase Divider check
      if (item.phase_name && item.phase_name !== currentPhase && !activeCategoryFilter) {
        currentPhase = item.phase_name;
        const lowerPhase = currentPhase.toLowerCase();
        const isLateOrNight = lowerPhase.includes('evening') || lowerPhase.includes('night') || lowerPhase.includes('dawn');
        const phaseIcon = isLateOrNight ? 'moon' : 'sun';

        // Format to sentence case overline: "Night & pre-dawn hours · 12:00 AM – 06:00 AM"
        let cleanPhase = currentPhase
          .replace(/[\u{1F300}-\u{1F9FF}]|[\u{2600}-\u{26FF}]|[\u{2700}-\u{27BF}]/gu, '')
          .trim();
        cleanPhase = cleanPhase.replace(/\((.*?)\)/, (m, span) => {
          const parts = span.split(/[-–]/).map((t) => formatTime12h(t.trim()));
          return `· ${parts.join(' – ')}`;
        });
        if (cleanPhase.includes('·')) {
          const [titlePart, ...rest] = cleanPhase.split('·');
          const timePart = rest.join('·');
          const trimmed = titlePart.trim();
          cleanPhase = `${trimmed.charAt(0).toUpperCase()}${trimmed.slice(1).toLowerCase()} · ${timePart.trim()}`;
        }

        listHtml += `
          <li class="phase-sticky-divider">
            ${renderIcon(phaseIcon, 'phase-icon', 'width: 13px; height: 13px; color: var(--text-3); flex-shrink: 0;')}
            <span>${cleanPhase}</span>
          </li>
        `;
      }

      const isGap = item.is_gap || item.category === 'Offline / Rest' || item.category === 'System';
      const meta = getCategoryMeta(item.category);
      const isProtected = item.is_private || item.category === 'Protected';
      const iconName = isProtected ? 'lock' : meta.icon;
      const iconColor = isGap ? 'var(--cat-system)' : meta.hex;
      const start12 = formatTime12h(item.start);
      const end12 = formatTime12h(item.end);

      listHtml += `
        <li class="timeline-row ${isGap ? 'is-gap' : ''}"
            data-index="${idx}"
            data-block-id="${escapeHtml(item.id)}"
            data-proc="${escapeHtml(item.process)}"
            data-cat="${item.category}"
            data-title="${escapeHtml(item.title)}"
            data-dur="${item.formatted}"
            data-time="[${start12} &ndash; ${end12}]">
          <div class="timeline-rail" style="background-color: ${iconColor};"></div>
          <span class="timeline-time-col">[${start12} &ndash; ${end12}]</span>
          <span class="timeline-dur-col">${item.formatted}</span>
          <div class="timeline-icon-col" style="color: ${iconColor};">
            ${renderIcon(iconName)}
          </div>
          <span class="timeline-title-col" title="${escapeHtml(item.title)}">${escapeHtml(item.title || item.process)}</span>
          <span class="timeline-app-col">${escapeHtml(item.process)}</span>
        </li>
      `;
    });

    // Filter meta for active category
    const catMeta = activeCategoryFilter ? getCategoryMeta(activeCategoryFilter) : null;
    const catColor = catMeta ? catMeta.hex : 'var(--accent)';

    // Dedicated Active Filter Bar (shown when a category or app is selected)
    let filterBarHtml = '';
    const hasFilter = Boolean(activeCategoryFilter || activeAppFilter || state.activeTimeRange);
    if (hasFilter) {
      let chipsHtml = '';
      if (state.activeTimeRange) {
        const label = value => new Date(value).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
        chipsHtml += `<div class="timeline-filter-chip-active">Range: ${label(state.activeTimeRange.start)} – ${label(state.activeTimeRange.end)} <button id="clearRangeBtn" type="button" aria-label="Clear time range">×</button></div>`;
      }
      if (activeCategoryFilter) {
        chipsHtml += `
          <div class="timeline-filter-chip-active">
            <span class="filter-chip-dot" style="background-color: ${catColor};"></span>
            <span class="filter-chip-text">
              Category: <strong>${activeCategoryFilter}</strong>
            </span>
            <button id="clearCategoryFilterBtn" type="button" class="filter-chip-remove" title="Clear category filter" aria-label="Clear category filter">
              ${renderIcon('x')}
            </button>
          </div>
        `;
      }
      if (activeAppFilter) {
        chipsHtml += `
          <div class="timeline-filter-chip-active">
            <span class="filter-chip-dot" style="background-color: var(--accent);"></span>
            <span class="filter-chip-text">
              App: <strong>${escapeHtml(activeAppFilter)}</strong>
            </span>
            <button id="clearAppFilterBtn" type="button" class="filter-chip-remove" title="Clear app filter" aria-label="Clear app filter">
              ${renderIcon('x')}
            </button>
          </div>
        `;
      }
      filterBarHtml = `
        <div class="timeline-filter-bar">
          ${chipsHtml}
          <button id="clearFilterLink" type="button" class="filter-reset-link" title="Show all sessions">
            Show all (${allItems.length})
          </button>
        </div>
      `;
    }

    // Preserve current scroll position before re-rendering
    const prevScrollWrapper = containerEl.querySelector('.timeline-scroll-wrapper');
    const prevScrollTop = prevScrollWrapper ? prevScrollWrapper.scrollTop : 0;

    containerEl.innerHTML = `
      <div class="panel-card timeline-card-wrapper">
        <div class="timeline-card-header ${hasFilter ? 'has-active-filter' : ''}">
          <div class="timeline-header-main">
            <div class="panel-title-group">
              <span class="panel-title">Timeline</span>
              <span class="stat-badge" style="background: var(--bg-2); border: 1px solid var(--border-1); padding: 2px 8px; border-radius: var(--r-full); font-size: 11px; font-variant-numeric: tabular-nums;">
                ${filteredItems.length} ${filteredItems.length === 1 ? 'session' : 'sessions'}
              </span>
            </div>

            <div class="timeline-controls-group">
              <!-- Density Toggle with a11y -->
              <div class="density-toggle-group" role="group" aria-label="Row density">
                <button class="density-btn ${timelineDensity === 'comfortable' ? 'active' : ''}"
                        data-density="comfortable"
                        type="button"
                        aria-pressed="${timelineDensity === 'comfortable' ? 'true' : 'false'}"
                        title="Comfortable row density">
                  Comfortable
                </button>
                <button class="density-btn ${timelineDensity === 'compact' ? 'active' : ''}"
                        data-density="compact"
                        type="button"
                        aria-pressed="${timelineDensity === 'compact' ? 'true' : 'false'}"
                        title="Compact row density">
                  Compact
                </button>
              </div>

              <!-- Jump to Now (if today) -->
              ${
                selectedDate === 'today'
                  ? `<button class="timeline-jump-btn" id="jumpToNowBtn" type="button" title="Jump to latest events">
                      ${renderIcon('activity')} <span>Jump to now</span>
                     </button>`
                  : ''
              }
            </div>
          </div>

          ${filterBarHtml}
        </div>

        <div class="timeline-scroll-wrapper">
          <ol class="timeline-list density-${timelineDensity}" id="timelineStreamList">
            ${listHtml || '<li style="padding: 40px 0; text-align: center; color: var(--text-3); font-size: 12px;">No sessions found for this view.</li>'}
            <li class="timeline-sentinel" id="timelineSentinel"></li>
          </ol>
        </div>
      </div>
    `;

    // Restore scroll position after DOM replacement or auto-scroll to bottom on initial today load
    const newScrollWrapper = containerEl.querySelector('.timeline-scroll-wrapper');
    if (newScrollWrapper) {
      if (shouldInitialJump) {
        requestAnimationFrame(() => {
          if (newScrollWrapper) newScrollWrapper.scrollTop = newScrollWrapper.scrollHeight;
        });
      } else if (!isJumping && prevScrollTop > 0) {
        newScrollWrapper.scrollTop = prevScrollTop;
      }
    }

    // ------------------------------------------------------------------------
    // Event Handlers & Virtualization Sentinel
    // ------------------------------------------------------------------------

    // Clear filter buttons
    const clearRangeBtn = containerEl.querySelector('#clearRangeBtn');
    if (clearRangeBtn) clearRangeBtn.onclick = () => store.setState({activeTimeRange:null});
    const clearCatBtn = containerEl.querySelector('#clearCategoryFilterBtn');
    if (clearCatBtn) {
      clearCatBtn.onclick = (e) => {
        e.stopPropagation();
        store.setState({ activeCategoryFilter: null });
      };
    }
    const clearAppBtn = containerEl.querySelector('#clearAppFilterBtn');
    if (clearAppBtn) {
      clearAppBtn.onclick = (e) => {
        e.stopPropagation();
        store.setState({ activeAppFilter: null });
      };
    }
    const clearLink = containerEl.querySelector('#clearFilterLink');
    if (clearLink) {
      clearLink.onclick = (e) => {
        e.stopPropagation();
        store.setState({ activeCategoryFilter: null, activeAppFilter: null, activeTimeRange:null });
      };
    }

    // Density toggle buttons
    const densityBtns = containerEl.querySelectorAll('.density-btn');
    densityBtns.forEach((btn) => {
      btn.onclick = () => {
        const d = btn.dataset.density;
        localStorage.setItem('agy_timeline_density', d);
        store.setState({ timelineDensity: d });
      };
    });

    // Jump to now (Loads all sessions and smoothly scrolls to the latest)
    const jumpBtn = containerEl.querySelector('#jumpToNowBtn');
    if (jumpBtn) {
      jumpBtn.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        isJumping = true;
        visibleCount = filteredItems.length;
        render(store.getState(), true);
        const wrapper = containerEl.querySelector('.timeline-scroll-wrapper');
        if (wrapper) {
          wrapper.scrollTo({ top: wrapper.scrollHeight, behavior: 'smooth' });
          setTimeout(() => {
            if (wrapper) wrapper.scrollTop = wrapper.scrollHeight;
            isJumping = false;
          }, 350);
        }
      };
    }

    // Row Click -> Popover
    const streamList = containerEl.querySelector('#timelineStreamList');
    if (streamList) {
      streamList.onclick = (e) => {
        const row = e.target.closest('.timeline-row');
        if (!row) return;
        e.stopPropagation();

        const { proc, cat, title, dur, time } = row.dataset;
        const rect = row.getBoundingClientRect();
        const popTop = (rect.bottom + 160 > window.innerHeight)
          ? Math.max(10, rect.top - 140)
          : rect.bottom + 4;
        const popLeft = Math.max(12, Math.min(rect.left + 80, window.innerWidth - 300));

        popoverEl.innerHTML = `
          <div class="popover-menu" style="left: ${popLeft}px; top: ${popTop}px;">
            <div style="font-weight: 600; font-size: 12px; color: var(--text-1); margin-bottom: 4px;">
              ${escapeHtml(proc)}
            </div>
            <div style="font-size: 11px; color: var(--text-2); margin-bottom: 8px; word-break: break-word;">
              ${escapeHtml(title)}
            </div>
            <div style="font-family: var(--font-mono); font-size: 10px; color: var(--text-3); margin-bottom: 8px;">
              ${escapeHtml(time)} &bull; ${escapeHtml(dur)} &bull; ${escapeHtml(cat)}
            </div>
            <div style="border-top: 1px solid var(--border-1); padding-top: 6px; display: flex; flex-direction: column; gap: 4px;">
              <div class="popover-menu-item" id="filterByAppBtn">
                ${renderIcon('search')}
                <span>Filter to this app</span>
              </div>
              <div class="popover-menu-item" id="filterByCatBtn">
                ${renderIcon('activity')}
                <span>Filter to category "${cat}"</span>
              </div>
              <button class="popover-menu-item" id="correctSessionBtn" type="button">Correct classification…</button>
            </div>
          </div>
        `;

        const filterCatBtn = popoverEl.querySelector('#filterByCatBtn');
        popoverEl.querySelector('#correctSessionBtn').onclick=()=>{openCorrection(visibleItems[Number(row.dataset.index)],timelineData.date);closePopover();};
        if (filterCatBtn) {
          filterCatBtn.onclick = () => {
            store.setState({ activeCategoryFilter: cat });
            closePopover();
          };
        }

        const filterAppBtn = popoverEl.querySelector('#filterByAppBtn');
        if (filterAppBtn) {
          filterAppBtn.onclick = () => {
            store.setState({ activeAppFilter: proc });
            store.showToast(`Filtered to ${proc}`, 'ok');
            closePopover();
          };
        }
      };
    }

    // IntersectionObserver Virtualization Sentinel
    if (observer) {
      observer.disconnect();
      observer = null;
    }
    const sentinel = containerEl.querySelector('#timelineSentinel');
    if (sentinel && filteredItems.length > visibleCount) {
      observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting) {
          visibleCount = Math.min(visibleCount + CHUNK_SIZE, filteredItems.length);
          render(store.getState(),true);
        }
      });
      observer.observe(sentinel);
    }
  }

  store.subscribe(render);
}
