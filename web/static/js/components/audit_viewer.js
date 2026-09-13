/**
 * Executive Audit Report Viewer (Slide-in Right Sheet Drawer).
 * Linear typography scale, hairline tables, ghost actions [Copy, Download, Send Email].
 */

import { store, renderIcon } from '../state.js';

function renderMarkdownBasic(md) {
  if (!md) return '<p style="color: var(--text-3); text-align: center; padding: 40px 0;">No report content available.</p>';

  let html = md
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // Markdown Tables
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

  // Inline Code
  html = html.replace(/`([^`]+)`/gim, '<code style="background: var(--bg-2); padding: 2px 6px; border-radius: 4px; color: var(--accent); font-family: var(--font-mono); font-size: 11px;">$1</code>');

  // Lists
  html = html.replace(/^\s*-\s+(.*$)/gim, '<li>$1</li>');

  // Paragraphs
  html = html.replace(/\n\n/gim, '</p><p>');

  return `<p>${html}</p>`;
}

export function initAuditViewer(containerEl) {
  if (!containerEl) return;

  function closeDrawer() {
    store.setState({ isDrawerOpen: false });
  }

  // Close on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && store.getState().isDrawerOpen) {
      closeDrawer();
    }
  });

  function render(state) {
    const { isDrawerOpen, auditReport, selectedDate } = state;
    const activeClass = isDrawerOpen ? 'active' : '';
    const dateLabel = auditReport?.date || selectedDate;
    const scoreVal = auditReport?.focus_score;
    const scoreBadge = scoreVal && scoreVal !== 'N/A'
      ? `<span class="focus-state-chip" style="color: var(--ok); border-color: rgba(63, 185, 80, 0.4); background: rgba(63, 185, 80, 0.1);">
           Focus Score: ${scoreVal}/10
         </span>`
      : '';

    const contentHtml = auditReport?.exists && auditReport.report_markdown
      ? renderMarkdownBasic(auditReport.report_markdown)
      : `<div style="text-align: center; padding: 60px 20px; color: var(--text-3);">
          <div style="font-size: 24px; margin-bottom: 12px; color: var(--accent);">${renderIcon('file-text')}</div>
          <p style="font-size: 14px; font-weight: 500; color: var(--text-1);">No audit report recorded for ${dateLabel}</p>
          <p style="font-size: 12px; margin-top: 8px;">Trigger an audit via the top bar to synthesize today's activities with Gemini.</p>
         </div>`;

    containerEl.innerHTML = `
      <div class="drawer-backdrop ${activeClass}" id="drawerBackdrop"></div>
      <aside class="drawer-sheet ${activeClass}" aria-label="Executive Focus Audit Report">
        <div class="drawer-header">
          <div class="drawer-header-left">
            <span class="drawer-title">Executive Chronicle &bull; ${dateLabel}</span>
            ${scoreBadge}
          </div>
          <button class="btn-ghost" id="closeDrawerBtn" style="padding: 4px 8px;" title="Close drawer (Esc)">
            ${renderIcon('x')}
          </button>
        </div>

        <div class="drawer-body">
          ${contentHtml}
        </div>

        <div class="drawer-footer">
          <button class="btn-ghost" id="copyMarkdownBtn" title="Copy raw markdown to clipboard">
            ${renderIcon('copy')}
            <span id="copyBtnText">Copy markdown</span>
          </button>

          <button class="btn-ghost" id="downloadReportBtn" title="Download report as markdown file">
            ${renderIcon('download')}
            <span>Download .md</span>
          </button>
        </div>
      </aside>
    `;

    // Event Bindings
    const backdrop = containerEl.querySelector('#drawerBackdrop');
    if (backdrop) backdrop.onclick = closeDrawer;

    const closeBtn = containerEl.querySelector('#closeDrawerBtn');
    if (closeBtn) closeBtn.onclick = closeDrawer;

    const copyBtn = containerEl.querySelector('#copyMarkdownBtn');
    if (copyBtn && auditReport?.report_markdown) {
      copyBtn.onclick = async () => {
        try {
          await navigator.clipboard.writeText(auditReport.report_markdown);
          const copyText = containerEl.querySelector('#copyBtnText');
          if (copyText) copyText.textContent = 'Copied!';
          store.showToast('Report copied to clipboard', 'ok');
          setTimeout(() => {
            if (copyText) copyText.textContent = 'Copy markdown';
          }, 2000);
        } catch (err) {
          store.showToast('Failed to copy to clipboard', 'danger');
        }
      };
    }

    const downloadBtn = containerEl.querySelector('#downloadReportBtn');
    if (downloadBtn && auditReport?.report_markdown) {
      downloadBtn.onclick = () => {
        const blob = new Blob([auditReport.report_markdown], { type: 'text/markdown;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Executive_Audit_${dateLabel}.md`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        store.showToast(`Downloaded Executive_Audit_${dateLabel}.md`, 'ok');
      };
    }
  }

  store.subscribe(render);
}
