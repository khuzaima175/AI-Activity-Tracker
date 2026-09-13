/**
 * Chronological Timeline Stream component.
 */

import { store } from '../state.js';

export function initTimelineStream(containerEl) {
  if (!containerEl) return;

  function render(state) {
    const { timelineData } = state;
    if (!timelineData) {
      containerEl.innerHTML = `
        <div class="card-section">
          <div class="section-header">
            <div class="section-title">
              <span class="icon">🕒</span>
              <span>Chronological Flow &amp; Routine</span>
            </div>
          </div>
          <div style="color: var(--text-muted); font-size: 0.85rem; padding: 20px 0; text-align: center;">
            Loading timeline events...
          </div>
        </div>
      `;
      return;
    }

    let phasesHtml = '';

    if (!timelineData.phases || timelineData.phases.length === 0) {
      phasesHtml = `
        <div style="color: var(--text-muted); font-size: 0.85rem; padding: 40px 0; text-align: center;">
          No timeline events recorded yet for this date.
        </div>
      `;
    } else {
      for (const phase of timelineData.phases) {
        let itemsHtml = '';
        for (const item of phase.items) {
          const isGapOrSleep = item.is_gap || item.category === 'Offline / Rest';
          const cardStyle = isGapOrSleep ? 'opacity: 0.75; border-style: dashed;' : '';

          itemsHtml += `
            <div class="timeline-event-card" style="${cardStyle}">
              <span class="event-time-badge">[${item.start} - ${item.end}]</span>
              <span class="event-dur-badge">(${item.formatted})</span>
              <span class="event-badge-icon">${item.badge}</span>
              <div class="event-desc">
                <span class="event-proc">${item.process}</span>
                <span class="event-title" title="${item.title}">${item.title}</span>
              </div>
            </div>
          `;
        }

        phasesHtml += `
          <div class="phase-banner">${phase.phase_name}</div>
          <div style="display: flex; flex-direction: column; gap: 6px; margin: 8px 0 16px 0;">
            ${itemsHtml}
          </div>
        `;
      }
    }

    containerEl.innerHTML = `
      <div class="card-section" style="position: sticky; top: 92px;">
        <div class="section-header">
          <div class="section-title">
            <span class="icon">🕒</span>
            <span>Chronological Daily Flow</span>
          </div>
          <span class="stat-badge" style="font-family: var(--font-mono); color: var(--accent-cyan);">
            ${timelineData.total_items} sessions
          </span>
        </div>

        <div class="timeline-stream-container">
          ${phasesHtml}
        </div>
      </div>
    `;
  }

  store.subscribe(render);
}
