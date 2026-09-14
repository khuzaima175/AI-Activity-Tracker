/**
 * Settings & System Configuration Drawer Modal.
 * Provides controls for tracking thresholds, privacy scrubbing, and data exports.
 */

import { store, renderIcon } from '../state.js';

export function initSettingsViewer(containerEl) {
  if (!containerEl) return;

  function closeSettings() {
    store.setState({ isSettingsOpen: false });
  }

  // Close on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && store.getState().isSettingsOpen) {
      closeSettings();
    }
  });

  function render(state) {
    const { isSettingsOpen, statusData, timelineData, selectedDate } = state;
    const activeClass = isSettingsOpen ? 'active' : '';

    containerEl.innerHTML = `
      <div class="settings-backdrop ${activeClass}" id="settingsBackdrop"></div>
      <aside class="settings-sheet ${activeClass}" aria-label="System Settings &amp; Configuration">
        <div class="drawer-header">
          <div class="drawer-header-left">
            <span class="drawer-title">System &amp; Privacy Settings</span>
          </div>
          <button class="btn-ghost" id="closeSettingsBtn" style="padding: 4px 8px;" title="Close settings (Esc)">
            ${renderIcon('x')}
          </button>
        </div>

        <div class="settings-body">
          <!-- Section 1: Sensory Engine -->
          <div class="settings-section-card">
            <div class="settings-section-title">
              ${renderIcon('activity')}
              <span>Sensory Engine &amp; Focus Tracker</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Sampling Resolution</span>
              <span class="settings-value">5.0 seconds</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">AFK Screen Break Threshold</span>
              <span class="settings-value">180s (3m) &bull; Meeting: 1800s (30m)</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Biological Day Cycle</span>
              <span class="settings-value">04:00 AM &rarr; 04:00 AM</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Background CPU Overhead</span>
              <span class="settings-value" style="color: var(--ok);">&lt; 0.1% CPU</span>
            </div>
          </div>

          <!-- Section 2: Privacy & Scrubbing -->
          <div class="settings-section-card">
            <div class="settings-section-title">
              ${renderIcon('lock')}
              <span>Privacy &amp; Security Shield</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Sensitive Data Scrubbing</span>
              <span class="settings-value" style="color: var(--ok);">Active &bull; Client-Side</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Private Browser Isolation</span>
              <span class="settings-value">Titles masked as [Private]</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Data Ownership</span>
              <span class="settings-value">100% Local Machine</span>
            </div>
          </div>

          <!-- Section 3: Data Management -->
          <div class="settings-section-card">
            <div class="settings-section-title">
              ${renderIcon('file-text')}
              <span>Data Management &amp; Backup</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Active State File</span>
              <span class="settings-value">data/temp_today.json</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Daily Archives Folder</span>
              <span class="settings-value">data/archive/ &bull; daily_logs/</span>
            </div>
            <div style="margin-top: 12px; display: flex; gap: 8px;">
              <button class="btn-ghost" id="exportDataBtn" style="font-size: 12px;">
                ${renderIcon('download')}
                <span>Export ${selectedDate} JSON</span>
              </button>
            </div>
          </div>

          <!-- Section 4: AI Daily Auditor -->
          <div class="settings-section-card">
            <div class="settings-section-title">
              ${renderIcon('sparkles')}
              <span>AI Executive Synthesis</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">LLM Reasoning Engine</span>
              <span class="settings-value">Gemini 3.5 Flash Lite</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Automated Audit Schedule</span>
              <span class="settings-value">Nightly @ 04:00 AM (Rollover)</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Dispatch Channels</span>
              <span class="settings-value">Email &bull; Windows Toast</span>
            </div>
          </div>
        </div>
      </aside>
    `;

    // Event Bindings
    const backdrop = containerEl.querySelector('#settingsBackdrop');
    if (backdrop) backdrop.onclick = closeSettings;

    const closeBtn = containerEl.querySelector('#closeSettingsBtn');
    if (closeBtn) closeBtn.onclick = closeSettings;

    const exportBtn = containerEl.querySelector('#exportDataBtn');
    if (exportBtn) {
      exportBtn.onclick = () => {
        const dataToExport = {
          date: selectedDate,
          status: statusData,
          timeline: timelineData,
          exported_at: new Date().toISOString(),
        };
        const blob = new Blob([JSON.stringify(dataToExport, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `silent_auditor_export_${selectedDate}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        store.showToast(`Exported ${selectedDate} data`, 'ok');
      };
    }
  }

  store.subscribe(render);
}
