/**
 * Settings & System Configuration Drawer Modal.
 * Provides controls for tracking thresholds, privacy scrubbing, and data exports.
 */

import { store, renderIcon, escapeHtml } from '../state.js';
import { PALETTE_OPTIONS, BACKDROP_OPTIONS, ACCENT_TOKENS, getAppearance, setAppearance } from './appearance.js';

export function initSettingsViewer(containerEl) {
  if (!containerEl) return;

  let lastSettingsHash = '';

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
    const { isSettingsOpen, statusData, selectedDate } = state;
    const settings = statusData?.settings || {};
    const settingsHash = JSON.stringify([isSettingsOpen, settings, selectedDate]);
    if (settingsHash === lastSettingsHash) {
      return;
    }
    if (isSettingsOpen && containerEl.contains(document.activeElement) && document.activeElement?.tagName === 'SELECT') {
      return;
    }
    lastSettingsHash = settingsHash;
    containerEl.setAttribute('aria-hidden', String(!isSettingsOpen));
    const prevBody = containerEl.querySelector('.settings-body');
    const prevScrollTop = prevBody ? prevBody.scrollTop : 0;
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
          <div class="settings-section-card"><div class="settings-section-title">Appearance &amp; navigation</div>
            <div class="settings-row"><label for="themePreference">Theme</label><select id="themePreference"><option value="system">System</option><option value="dark">Dark</option><option value="light">Light</option></select></div>
            <div class="settings-row"><label for="palettePreference">Surface Palette</label><select id="palettePreference">${PALETTE_OPTIONS.map((p) => `<option value="${p.id}">${p.label}</option>`).join('')}</select></div>
            <div class="settings-row"><label for="accentPreference">Accent</label><select id="accentPreference">${Object.entries(ACCENT_TOKENS).map(([id, tok]) => `<option value="${id}">${tok.label}</option>`).join('')}</select></div>
            <div class="settings-row"><label for="backdropPreference">Atmospheric Backdrop</label><select id="backdropPreference">${BACKDROP_OPTIONS.map((b) => `<option value="${b.id}">${b.label}</option>`).join('')}</select></div>
            <div class="settings-row"><label for="motionPreference">Backdrop Motion</label><select id="motionPreference"><option value="ambient">Ambient (Auto-pauses)</option><option value="still">Still (0-frame static)</option></select></div>
            <div class="settings-row"><span>Command palette</span><span>Ctrl+K / Cmd+K</span></div>
          </div>
          <!-- Section 1: Sensory Engine -->
          <div class="settings-section-card">
            <div class="settings-section-title">
              ${renderIcon('activity')}
              <span>Sensory Engine &amp; Focus Tracker</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Sampling Resolution</span>
              <span class="settings-value">${settings.tick_seconds ?? '—'} seconds</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">AFK Screen Break Threshold</span>
              <span class="settings-value">${settings.idle_seconds ?? '—'}s &bull; Call: ${settings.meeting_idle_seconds ?? '—'}s</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Biological Day Cycle</span>
              <span class="settings-value">${String(settings.cutoff_hour ?? 4).padStart(2,'0')}:00 → next day</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Session split threshold</span>
              <span class="settings-value">${settings.session_gap_minutes ?? '—'} minutes offline</span>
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
              <span class="settings-value">Server-side capture masking</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Private Browser Isolation</span>
              <span class="settings-value">Configured title rules</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Data Ownership</span>
              <span class="settings-value">Local logs · Cloud sync ${settings.cloud_sync ? 'enabled' : 'disabled'} · Gemini audits when requested/scheduled</span>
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
              <span class="settings-value">${escapeHtml(settings.ai_model || 'Not loaded')}</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Automated Audit Schedule</span>
              <span class="settings-value">${escapeHtml(settings.audit_schedule || 'Not loaded')} · tracker local time</span>
            </div>
            <div class="settings-row">
              <span class="settings-label">Dispatch Channels</span>
              <span class="settings-value">${escapeHtml(settings.delivery_mode || 'Not loaded')} mode · toast ${settings.toast_enabled?'enabled':'disabled'}</span>
            </div>
          </div>
        </div>
      </aside>
    `;
    const theme = containerEl.querySelector('#themePreference');
    const palette = containerEl.querySelector('#palettePreference');
    const accent = containerEl.querySelector('#accentPreference');
    const backdropEl = containerEl.querySelector('#backdropPreference');
    const motion = containerEl.querySelector('#motionPreference');

    const syncControls = () => {
      const cur = getAppearance();
      if (theme) theme.value = cur.theme;
      if (palette) palette.value = cur.palette;
      if (accent) accent.value = cur.accent;
      if (backdropEl) backdropEl.value = cur.backdrop;
      if (motion) motion.value = cur.motion;
    };
    syncControls();

    if (theme) theme.onchange = () => setAppearance({ theme: theme.value });
    if (palette) palette.onchange = () => setAppearance({ palette: palette.value });
    if (accent) accent.onchange = () => setAppearance({ accent: accent.value });
    if (backdropEl) backdropEl.onchange = () => setAppearance({ backdrop: backdropEl.value });
    if (motion) motion.onchange = () => setAppearance({ motion: motion.value });

    if (!containerEl.dataset.appearanceSynced) {
      containerEl.dataset.appearanceSynced = '1';
      window.addEventListener('agy:appearancechange', () => {
        const cur = getAppearance();
        const t = containerEl.querySelector('#themePreference');
        const p = containerEl.querySelector('#palettePreference');
        const a = containerEl.querySelector('#accentPreference');
        const b = containerEl.querySelector('#backdropPreference');
        const m = containerEl.querySelector('#motionPreference');
        if (t) t.value = cur.theme;
        if (p) p.value = cur.palette;
        if (a) a.value = cur.accent;
        if (b) b.value = cur.backdrop;
        if (m) m.value = cur.motion;
      });
    }

    // Event Bindings
    const backdrop = containerEl.querySelector('#settingsBackdrop');
    if (backdrop) backdrop.onclick = closeSettings;

    const closeBtn = containerEl.querySelector('#closeSettingsBtn');
    if (closeBtn) closeBtn.onclick = closeSettings;

    const exportBtn = containerEl.querySelector('#exportDataBtn');
    if (exportBtn) {
      exportBtn.onclick = () => {
        const curState = store.getState();
        const dataToExport = {
          date: curState.selectedDate,
          status: curState.statusData,
          timeline: curState.timelineData,
          exported_at: new Date().toISOString(),
        };
        const blob = new Blob([JSON.stringify(dataToExport, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `silent_auditor_export_${curState.selectedDate}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        store.showToast(`Exported ${curState.selectedDate} data`, 'ok');
      };
    }

    const newBody = containerEl.querySelector('.settings-body');
    if (newBody && prevScrollTop > 0) {
      newBody.scrollTop = prevScrollTop;
    }
  }

  store.subscribe(render);
}
