/**
 * Day Ribbon 🎗️ Component
 * Full-width biological day horizontal timeline strip (04:00 -> now)
 * Segments = categories, gaps = hatched neutral, white "now" marker with soft pulsing halo.
 */

import { store, getCategoryMeta, renderIcon, formatTime12h } from '../state.js';

function parseTimeToBioSec(timeStr) {
  if (!timeStr) return 0;
  const parts = timeStr.split(':').map((n) => parseInt(n, 10));
  const h = parts[0] || 0;
  const m = parts[1] || 0;
  const s = parts[2] || 0;
  let sec = h * 3600 + m * 60 + s;
  // Biological day starts at 04:00 (14,400s)
  if (sec < 14400) {
    sec += 86400; // Past midnight belongs to late-night cycle
  }
  return sec;
}

export function initDayRibbon(containerEl) {
  if (!containerEl) return;

  // Tooltip element
  let tooltipEl = document.getElementById('ribbonTooltip');
  if (!tooltipEl) {
    tooltipEl = document.createElement('div');
    tooltipEl.id = 'ribbonTooltip';
    tooltipEl.className = 'ribbon-tooltip';
    document.body.appendChild(tooltipEl);
  }

  let lastTimelineData = null;
  let lastSelectedDate = null;

  function render(state) {
    const { timelineData, selectedDate } = state;
    if (timelineData === lastTimelineData && selectedDate === lastSelectedDate) {
      return;
    }
    lastTimelineData = timelineData;
    lastSelectedDate = selectedDate;

    if (!timelineData) {
      containerEl.innerHTML = '';
      return;
    }

    const bioStartSec = 14400; // 04:00:00
    const bioTotalSec = 86400; // 24 hours

    // Gather flat items
    const flatItems = [];
    if (timelineData.phases) {
      for (const phase of timelineData.phases) {
        if (phase.items) {
          for (const item of phase.items) {
            flatItems.push(item);
          }
        }
      }
    }

    let segmentsHtml = '';
    flatItems.forEach((item, idx) => {
      const startSec = parseTimeToBioSec(item.start);
      let endSec = parseTimeToBioSec(item.end);
      if (endSec < startSec) {
        endSec += 86400;
      }
      const rawDuration = Math.max(endSec - startSec, 15);

      const leftPct = ((startSec - bioStartSec) / bioTotalSec) * 100;
      const widthPct = Math.max((rawDuration / bioTotalSec) * 100, 0.25);

      const isGap = item.is_gap || item.category === 'Offline / Rest' || item.category === 'System';
      const catMeta = getCategoryMeta(item.category);
      const bgStyle = isGap ? '' : `background-color: ${catMeta.hex};`;
      const hatchedClass = isGap ? 'hatched' : '';

      segmentsHtml += `
        <div class="day-ribbon-segment ${hatchedClass}"
             style="left: ${leftPct.toFixed(2)}%; width: ${widthPct.toFixed(2)}%; ${bgStyle}"
             data-index="${idx}"
             data-start="${item.start}"
             data-end="${item.end}"
             data-dur="${item.formatted}"
             data-proc="${item.process}"
             data-title="${item.title.replace(/"/g, '&quot;')}"
             data-cat="${item.category}"
             tabindex="0"
             role="button"
             aria-label="${item.category}: ${item.formatted} (${formatTime12h(item.start)} to ${formatTime12h(item.end)}) - ${item.process}">
        </div>
      `;
    });

    // Compute "Now" marker position and future region
    let nowMarkerHtml = '';
    let futureRegionHtml = '';
    if (selectedDate === 'today') {
      const now = new Date();
      const currentBioSec = parseTimeToBioSec(
        `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`
      );
      const nowPct = Math.min(Math.max(((currentBioSec - bioStartSec) / bioTotalSec) * 100, 0), 100);
      const timeLabel = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', hour12: true });

      nowMarkerHtml = `
        <div class="day-ribbon-now-marker" style="left: ${nowPct.toFixed(2)}%;" title="Now · ${timeLabel}" tabindex="0" role="img" aria-label="Current time: ${timeLabel}">
          <span class="day-ribbon-now-badge">${timeLabel}</span>
          <div class="day-ribbon-now-hairline" aria-hidden="true"></div>
        </div>
      `;

      if (nowPct < 100) {
        futureRegionHtml = `
          <div class="day-ribbon-future" style="left: ${nowPct.toFixed(2)}%; width: ${(100 - nowPct).toFixed(2)}%;" aria-hidden="true"></div>
        `;
      }
    }

    containerEl.innerHTML = `
      <div class="day-ribbon-card">
        <div class="day-ribbon-header">
          <div class="panel-title-group">
            <span class="panel-overline">Biological Day Activity Ribbon</span>
          </div>
          <div style="display: flex; align-items: center; gap: 12px; font-size: 11px; color: var(--text-3);">
            <span>04:00 AM &rarr; 04:00 AM (+1)</span>
          </div>
        </div>

        <div class="day-ribbon-track-wrapper">
          <div class="day-ribbon-track" id="ribbonTrack">
            ${segmentsHtml}
            ${futureRegionHtml}
            ${nowMarkerHtml}
          </div>
        </div>

        <div class="day-ribbon-scale">
          <span>4 AM</span>
          <span class="scale-intermediate">8 AM</span>
          <span>12 PM</span>
          <span class="scale-intermediate">4 PM</span>
          <span class="scale-intermediate">8 PM</span>
          <span class="scale-intermediate">12 AM</span>
          <span>4 AM</span>
        </div>
      </div>
    `;

    // Bind Hover Tooltip, Focus, & Click Event Listeners
    const track = containerEl.querySelector('#ribbonTrack');
    if (track) {
      const showTooltip = (seg, clientX, clientY) => {
        const { start, end, dur, proc, title, cat } = seg.dataset;
        const start12 = formatTime12h(start);
        const end12 = formatTime12h(end);
        tooltipEl.innerHTML = `
          <div class="ribbon-tooltip-title">${proc}: ${title}</div>
          <div class="ribbon-tooltip-meta">[${start12} – ${end12}] &bull; ${dur} &bull; ${cat}</div>
        `;
        tooltipEl.style.left = `${Math.min(clientX + 12, window.innerWidth - 240)}px`;
        tooltipEl.style.top = `${clientY - 42}px`;
        tooltipEl.classList.add('visible');
      };

      track.addEventListener('mousemove', (e) => {
        const seg = e.target.closest('.day-ribbon-segment');
        if (seg) {
          showTooltip(seg, e.clientX, e.clientY);
        } else {
          tooltipEl.classList.remove('visible');
        }
      });

      track.addEventListener('mouseleave', () => {
        tooltipEl.classList.remove('visible');
      });

      track.addEventListener('focusin', (e) => {
        const seg = e.target.closest('.day-ribbon-segment');
        if (seg) {
          const rect = seg.getBoundingClientRect();
          showTooltip(seg, rect.left, rect.top);
        }
      });

      track.addEventListener('focusout', () => {
        tooltipEl.classList.remove('visible');
      });

      const scrollToTimeline = (seg) => {
        const idx = seg.dataset.index;
        const targetRow = document.querySelector(`.timeline-row[data-index="${idx}"]`);
        if (targetRow) {
          targetRow.scrollIntoView({ behavior: 'smooth', block: 'center' });
          targetRow.classList.add('highlight-pulse');
          setTimeout(() => {
            targetRow.classList.remove('highlight-pulse');
          }, 1500);
        }
      };

      track.addEventListener('click', (e) => {
        const seg = e.target.closest('.day-ribbon-segment');
        if (seg) scrollToTimeline(seg);
      });

      track.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          const seg = e.target.closest('.day-ribbon-segment');
          if (seg) {
            e.preventDefault();
            scrollToTimeline(seg);
          }
        }
      });
    }
  }

  store.subscribe(render);
}
