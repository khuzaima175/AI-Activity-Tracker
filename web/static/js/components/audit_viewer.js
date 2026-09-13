/**
 * Executive Audit Report Viewer (Slide-in Drawer Modal).
 */

import { store } from '../state.js';

function renderMarkdownBasic(md) {
  if (!md) return '<p style="color: var(--text-muted);">No report content available.</p>';

  let html = md
    // Escape HTML tags to prevent XSS
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // Tables
  html = html.replace(/((?:\|[^\n]+\|\r?\n)+)/g, (match) => {
    const lines = match.trim().split(/\r?\n/);
    if (lines.length < 2) return match;
    let tableHtml = '<table><thead><tr>';
    const headerCells = lines[0].split('|').slice(1, -1);
    for (const c of headerCells) {
      tableHtml += `<th>${c.trim()}</th>`;
    }
    tableHtml += '</tr></thead><tbody>';

    for (let i = 2; i < lines.length; i++) {
      const cells = lines[i].split('|').slice(1, -1);
      tableHtml += '<tr>';
      for (const c of cells) {
        tableHtml += `<td>${c.trim()}</td>`;
      }
      tableHtml += '</tr>';
    }
    tableHtml += '</tbody></table>';
    return tableHtml;
  });

  // Headers
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');

  // Bold & Italic
  html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');
  html = html.replace(/\*(.*?)\*/gim, '<em>$1</em>');

  // Inline Code & Pre blocks
  html = html.replace(/`([^`]+)`/gim, '<code style="background: rgba(0,0,0,0.4); padding: 2px 5px; border-radius: 4px; color: var(--accent-cyan); font-family: var(--font-mono);">$1</code>');

  // Lists
  html = html.replace(/^\s*-\s+(.*$)/gim, '<li>$1</li>');

  // Paragraphs
  html = html.replace(/\n\n/gim, '</p><p>');

  return `<p>${html}</p>`;
}

export function initAuditViewer(containerEl) {
  if (!containerEl) return;

  function render(state) {
    const { isDrawerOpen, auditReport, selectedDate } = state;

    const activeClass = isDrawerOpen ? 'active' : '';
    const dateLabel = auditReport?.date || selectedDate;
    const scoreBadge = auditReport?.focus_score && auditReport.focus_score !== 'N/A'
      ? `<span class="stat-badge" style="background: var(--accent-cyan); color: #080C14; font-weight: 700; font-size: 0.82rem; padding: 4px 10px;">🎯 Focus Score: ${auditReport.focus_score}/10</span>`
      : '';

    const contentHtml = auditReport?.exists && auditReport.report_markdown
      ? renderMarkdownBasic(auditReport.report_markdown)
      : `<div style="text-align: center; padding: 60px 20px; color: var(--text-muted);">
          <div style="font-size: 2.5rem; margin-bottom: 12px;">📔</div>
          <p>No audit report has been generated yet for <strong>${dateLabel}</strong>.</p>
          <p style="font-size: 0.85rem; margin-top: 8px;">Click <strong>"Audit Now"</strong> in the top header to synthesize today's activities with Gemini.</p>
        </div>`;

    containerEl.innerHTML = `
      <div class="drawer-backdrop ${activeClass}" id="drawerBackdrop">
        <div class="drawer-panel">
          <div class="drawer-header">
            <div style="display: flex; align-items: center; gap: 12px;">
              <span style="font-size: 1.4rem;">📔</span>
              <div>
                <div style="font-size: 1.05rem; font-weight: 700; color: var(--text-pure);">Executive Daily Focus Audit</div>
                <div style="font-size: 0.78rem; color: var(--text-muted);">${dateLabel} ${auditReport?.generated_at ? `• Generated ${auditReport.generated_at}` : ''}</div>
              </div>
            </div>

            <div style="display: flex; align-items: center; gap: 10px;">
              ${scoreBadge}
              <button class="btn btn-secondary" id="copyMdBtn" title="Copy raw markdown report to clipboard">
                <span>📋</span>
                <span>Copy</span>
              </button>
              <button class="btn btn-secondary" id="closeDrawerBtn" style="padding: 6px 12px; font-size: 1rem;">
                ✕
              </button>
            </div>
          </div>

          <div class="drawer-body">
            ${contentHtml}
          </div>
        </div>
      </div>
    `;

    // Event handlers
    const backdrop = containerEl.querySelector('#drawerBackdrop');
    const closeBtn = containerEl.querySelector('#closeDrawerBtn');
    const copyBtn = containerEl.querySelector('#copyMdBtn');

    if (closeBtn) {
      closeBtn.onclick = () => store.setState({ isDrawerOpen: false });
    }

    if (backdrop) {
      backdrop.onclick = (e) => {
        if (e.target === backdrop) {
          store.setState({ isDrawerOpen: false });
        }
      };
    }

    if (copyBtn && auditReport?.report_markdown) {
      copyBtn.onclick = async () => {
        try {
          await navigator.clipboard.writeText(auditReport.report_markdown);
          copyBtn.innerHTML = '<span>✅</span><span>Copied!</span>';
          setTimeout(() => {
            copyBtn.innerHTML = '<span>📋</span><span>Copy</span>';
          }, 2000);
        } catch (e) {
          console.warn('Clipboard write failed:', e);
        }
      };
    }
  }

  store.subscribe(render);
}
