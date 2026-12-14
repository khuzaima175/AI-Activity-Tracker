/**
 * Day Ribbon 🎗️ Component
 * Full-width biological day horizontal timeline strip (04:00 -> now)
 * Segments = categories, gaps = hatched neutral, white "now" marker with soft pulsing halo.
 */

import { store, getCategoryMeta, renderIcon, formatTime12h, escapeHtml } from '../state.js';

function parseTimeToBioSec(timeStr, cutoff = 4) {
  if (!timeStr) return 0;
  const parts = timeStr.split(':').map((n) => parseInt(n, 10));
  const h = parts[0] || 0;
  const m = parts[1] || 0;
  const s = parts[2] || 0;
  let sec = h * 3600 + m * 60 + s;
  // Biological day starts at 04:00 (14,400s)
  if (sec < cutoff * 3600) {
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

  let lastTimelineHash = '';
  let lastSelectedDate = null;
  let lastRange = null;
  let dragging = false;

  function render(state) {
    const { timelineData, selectedDate } = state;
    if(containerEl.contains(document.activeElement)&&document.activeElement.tagName==='INPUT')return;
    const timelineHash = timelineData ? JSON.stringify(timelineData) : '';
    if (dragging || (timelineHash === lastTimelineHash && selectedDate === lastSelectedDate && state.activeTimeRange === lastRange)) {
      return;
    }
    lastTimelineHash = timelineHash;
    lastSelectedDate = selectedDate;
    lastRange = state.activeTimeRange;

    if (!timelineData) {
      containerEl.innerHTML = '';
      return;
    }

    const cutoff = timelineData.cutoff_hour ?? 4;
    const bioStartSec = cutoff * 3600;
    const bioTotalSec = 86400; // 24 hours
    const dayStart = new Date(timelineData.day_start_utc || `${timelineData.date}T${String(cutoff).padStart(2,'0')}:00:00`).getTime();
    const dayEnd = new Date(timelineData.day_end_utc || dayStart + 86400000).getTime();
    const dayMs = dayEnd - dayStart;
    const percentage = value => Math.min(100,Math.max(0,(new Date(value).getTime()-dayStart)/dayMs*100));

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
      const startSec = parseTimeToBioSec(item.start, cutoff);
      let endSec = parseTimeToBioSec(item.end, cutoff);
      if (endSec < startSec) {
        endSec += 86400;
      }
      const rawDuration = Math.max(endSec - startSec, 15);

      const leftPct = item.start_utc ? percentage(item.start_utc) : ((startSec - bioStartSec) / bioTotalSec) * 100;
      const widthPct = item.end_utc ? Math.max(percentage(item.end_utc)-leftPct, .05) : Math.max((rawDuration / bioTotalSec) * 100, 0.05);

      const isGap = item.is_gap || item.category === 'Offline / Rest' || item.category === 'System';
      const catMeta = getCategoryMeta(item.category);
      const bgStyle = isGap ? '' : `background-color: ${catMeta.hex};`;
      const hatchedClass = isGap ? 'hatched' : '';

      segmentsHtml += `
        <div class="day-ribbon-segment ${hatchedClass}"
             style="left: ${leftPct.toFixed(2)}%; width: ${widthPct.toFixed(2)}%; ${bgStyle}"
             data-index="${idx}"
             data-block-id="${escapeHtml(item.id)}"
             data-start="${item.start}"
             data-end="${item.end}"
             data-dur="${item.formatted}"
             data-proc="${escapeHtml(item.process)}"
             data-title="${escapeHtml(item.title)}"
             data-cat="${item.category}"
             tabindex="0"
             role="button"
             aria-label="${item.category}: ${item.formatted} (${formatTime12h(item.start)} to ${formatTime12h(item.end)}) - ${escapeHtml(item.process)}">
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
      const nowPct = percentage(now.toISOString());
      const timeLabel = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', hour12: true });

      nowMarkerHtml = `
        <div class="day-ribbon-now-marker" style="left: ${nowPct.toFixed(2)}%;" title="Now · ${timeLabel}" tabindex="0" role="img" aria-label="Current time: ${timeLabel}">
          <span class="day-ribbon-now-badge">Now · ${timeLabel}</span>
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
            <span>${String(cutoff).padStart(2,'0')}:00 → next day · drag to select</span>
          </div>
        </div>

        <div class="day-ribbon-track-wrapper">
          <div class="day-ribbon-track" id="ribbonTrack">
            ${segmentsHtml}
            ${futureRegionHtml}
            ${nowMarkerHtml}
            <div id="rangeBrush" class="range-brush" style="${state.activeTimeRange ? `left:${percentage(state.activeTimeRange.start)}%;width:${percentage(state.activeTimeRange.end)-percentage(state.activeTimeRange.start)}%` : 'display:none'}"></div>
          </div>
        </div>

        <div class="day-ribbon-scale">
          ${Array.from({length:7},(_,i) => `<span>${String((cutoff+i*4)%24).padStart(2,'0')}:00</span>`).join('')}
        </div>
        <form id="ribbonRangeForm" class="ribbon-range-controls"><label>From <input type="datetime-local" id="rangeFrom" required aria-label="Range start (device timezone)"></label><label>To <input type="datetime-local" id="rangeTo" required aria-label="Range end (device timezone)"></label><button type="submit">Apply range</button><button type="button" id="clearRibbonRange">Clear range</button><small>Time inputs use this device’s timezone.</small></form>
      </div>
    `;

    // Bind Hover Tooltip, Focus, & Click Event Listeners
    const track = containerEl.querySelector('#ribbonTrack');
    const localInput = stamp => {
      const value = new Date(stamp);
      return new Date(value.getTime()-value.getTimezoneOffset()*60000).toISOString().slice(0,16);
    };
    containerEl.querySelector('#rangeFrom').value = localInput(state.activeTimeRange?.start || dayStart);
    containerEl.querySelector('#rangeTo').value = localInput(state.activeTimeRange?.end || dayEnd);
    containerEl.querySelector('#clearRibbonRange').onclick = () => store.setState({activeTimeRange:null});
    containerEl.querySelector('#ribbonRangeForm').onsubmit = e => {
      e.preventDefault();
      const start = new Date(containerEl.querySelector('#rangeFrom').value), end = new Date(containerEl.querySelector('#rangeTo').value);
      if (end <= start || start.getTime()<dayStart || end.getTime()>dayEnd) {store.showToast('Choose a range inside this logical day','warn');return;}
      store.setState({activeTimeRange:{start:start.toISOString(),end:end.toISOString()}});
    };
    if (track) {
      const brush = track.querySelector('#rangeBrush');
      let originX, originPct, currentPct, wasDrag = false;
      const pointerPct = e => Math.max(0,Math.min(100,(e.clientX-track.getBoundingClientRect().left)/track.clientWidth*100));
      track.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        dragging = true; wasDrag = false; originX=e.clientX; originPct=pointerPct(e); currentPct=originPct;
        track.setPointerCapture(e.pointerId);
      });
      track.addEventListener('pointermove', e => {
        if (!dragging) return;
        currentPct=pointerPct(e);
        if (Math.abs(e.clientX-originX)>5) wasDrag=true;
        if (wasDrag) { brush.style.display='block';brush.style.left=`${Math.min(originPct,currentPct)}%`;brush.style.width=`${Math.abs(currentPct-originPct)}%`;tooltipEl.classList.remove('visible'); }
      });
      track.addEventListener('pointerup', () => {
        if (!dragging) return;
        dragging=false;
        if (wasDrag) store.setState({activeTimeRange:{start:new Date(dayStart+Math.min(originPct,currentPct)/100*dayMs).toISOString(),end:new Date(dayStart+Math.max(originPct,currentPct)/100*dayMs).toISOString()}});
      });
      track.addEventListener('pointercancel', () => {dragging=false;lastTimelineHash='';render(store.getState());});
      const showTooltip = (seg, clientX, clientY) => {
        const { start, end, dur, proc, title, cat } = seg.dataset;
        const start12 = formatTime12h(start);
        const end12 = formatTime12h(end);
        tooltipEl.innerHTML = `
          <div class="ribbon-tooltip-title">${escapeHtml(proc)}: ${escapeHtml(title)}</div>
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
        const targetRow = seg.dataset.blockId ? document.querySelector(`.timeline-row[data-block-id="${CSS.escape(seg.dataset.blockId)}"]`) : document.querySelector(`.timeline-row[data-index="${idx}"]`);
        if (targetRow) {
          targetRow.scrollIntoView({ behavior: 'smooth', block: 'center' });
          targetRow.classList.add('highlight-pulse');
          setTimeout(() => {
            targetRow.classList.remove('highlight-pulse');
          }, 1500);
        }
      };

      track.addEventListener('click', (e) => {
        if (wasDrag) {wasDrag=false;return;}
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
