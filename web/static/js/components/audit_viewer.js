/**
 * Executive Audit Report Viewer (Slide-in Right Sheet Drawer).
 * Linear typography scale, hairline tables, ghost actions [Copy, Download, Send Email].
 */

import { store, renderIcon, escapeHtml } from '../state.js';
import { fetchStatus, fetchTimeline, fetchAuditReport } from '../api.js';

function inlineFormat(text) {
  if (!text) return '';
  let s = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // Inline Code
  s = s.replace(/`([^`]+)`/g, '<code class="report-inline-code">$1</code>');
  // Bold
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  // Italic
  s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  s = s.replace(/_([^_]+)_/g, '<em>$1</em>');

  return s;
}

function renderMarkdownBasic(md) {
  if (!md) return '<p style="color: var(--text-3); text-align: center; padding: 40px 0;">No report content available.</p>';

  const rawText = md.replace(/\r\n/g, '\n');
  const rawBlocks = rawText.split(/\n\s*\n/);
  const outBlocks = [];

  for (let block of rawBlocks) {
    block = block.trim();
    if (!block) continue;

    // 1. Table Block
    if (block.startsWith('|') && block.includes('\n')) {
      const lines = block.split('\n').map((l) => l.trim()).filter((l) => l.startsWith('|'));
      if (lines.length >= 2) {
        let tableHtml = '<div class="table-responsive"><table><thead><tr>';
        const headerCells = lines[0].split('|').slice(1, -1);
        for (const c of headerCells) {
          tableHtml += `<th>${inlineFormat(c.trim())}</th>`;
        }
        tableHtml += '</tr></thead><tbody>';

        const startIdx = lines[1].includes('---') ? 2 : 1;
        for (let i = startIdx; i < lines.length; i++) {
          const cells = lines[i].split('|').slice(1, -1);
          tableHtml += '<tr>';
          for (const c of cells) {
            tableHtml += `<td>${inlineFormat(c.trim())}</td>`;
          }
          tableHtml += '</tr>';
        }
        tableHtml += '</tbody></table></div>';
        outBlocks.push(tableHtml);
        continue;
      }
    }

    // 2. Headings
    if (/^#{1,4}\s+/.test(block)) {
      const lines = block.split('\n');
      const hLine = lines[0];
      const match = hLine.match(/^(#{1,4})\s+(.*)$/);
      if (match) {
        const level = match[1].length;
        const text = inlineFormat(match[2]);
        outBlocks.push(`<h${level}>${text}</h${level}>`);
        if (lines.length > 1) {
          const rest = lines.slice(1).join('\n');
          outBlocks.push(renderMarkdownBasic(rest));
        }
        continue;
      }
    }

    // 3. Blockquote
    if (block.startsWith('>')) {
      const quoteContent = block
        .split('\n')
        .map((l) => l.replace(/^>\s?/, ''))
        .join(' ');
      outBlocks.push(`<blockquote>${inlineFormat(quoteContent)}</blockquote>`);
      continue;
    }

    // 4. Unordered List (- or *)
    if (/^\s*[-*]\s+/.test(block)) {
      const rawItems = block.split(/\n\s*[-*]\s+/).filter(Boolean);
      const listItems = rawItems
        .map((it) => `<li>${inlineFormat(it.replace(/^\s*[-*]\s+/, '').trim())}</li>`)
        .join('');
      outBlocks.push(`<ul>${listItems}</ul>`);
      continue;
    }

    // 5. Ordered List (1. 2. 3.)
    if (/^\s*\d+\.\s+/.test(block)) {
      const rawItems = block.split(/\n\s*\d+\.\s+/).filter(Boolean);
      const listItems = rawItems
        .map((it) => `<li>${inlineFormat(it.replace(/^\s*\d+\.\s+/, '').trim())}</li>`)
        .join('');
      outBlocks.push(`<ol>${listItems}</ol>`);
      continue;
    }

    // 6. Regular Paragraph
    outBlocks.push(`<p>${inlineFormat(block.replace(/\n/g, '<br/>'))}</p>`);
  }

  return outBlocks.join('\n');
}

function bindReportActions(root, auditReport, dateLabel, copySelector, copyTextSelector, downloadSelector) {
  const copyBtn = root.querySelector(copySelector);
  if (copyBtn && auditReport?.report_markdown) {
    copyBtn.onclick = async () => {
      try {
        await navigator.clipboard.writeText(auditReport.report_markdown);
        const copyText = root.querySelector(copyTextSelector);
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

  const downloadBtn = root.querySelector(downloadSelector);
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

export function initAuditViewer(containerEl, pageEl = null) {
  if (!containerEl && !pageEl) return;

  let lastAuditHash = '';
  let lastPageHash = '';

  function closeDrawer() {
    store.setState({ isDrawerOpen: false });
  }

  // Close on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && store.getState().isDrawerOpen) {
      closeDrawer();
    }
  });

  function renderDrawer(state) {
    if (!containerEl) return;
    const { isDrawerOpen, auditReport, selectedDate } = state;
    const auditHash = JSON.stringify([isDrawerOpen, auditReport, selectedDate]);
    if (auditHash === lastAuditHash) {
      return;
    }
    lastAuditHash = auditHash;
    containerEl.setAttribute('aria-hidden', String(!isDrawerOpen));
    const prevBody = containerEl.querySelector('.drawer-body');
    const prevScrollTop = prevBody ? prevBody.scrollTop : 0;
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
          <p style="font-size: 14px; font-weight: 500; color: var(--text-1);">No audit report recorded for ${escapeHtml(String(dateLabel))}</p>
          <p style="font-size: 12px; margin-top: 8px;">Trigger an audit via the top bar to synthesize today's activities with Gemini.</p>
         </div>`;

    containerEl.innerHTML = `
      <div class="drawer-backdrop ${activeClass}" id="drawerBackdrop"></div>
      <aside class="drawer-sheet ${activeClass}" aria-label="Executive Focus Audit Report">
        <div class="drawer-header">
          <div class="drawer-header-left">
            <span class="drawer-title">Executive Chronicle &bull; ${escapeHtml(String(dateLabel))}</span>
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

    const backdrop = containerEl.querySelector('#drawerBackdrop');
    if (backdrop) backdrop.onclick = closeDrawer;

    const closeBtn = containerEl.querySelector('#closeDrawerBtn');
    if (closeBtn) closeBtn.onclick = closeDrawer;

    bindReportActions(containerEl, auditReport, dateLabel, '#copyMarkdownBtn', '#copyBtnText', '#downloadReportBtn');

    const newBody = containerEl.querySelector('.drawer-body');
    if (newBody && prevScrollTop > 0) {
      newBody.scrollTop = prevScrollTop;
    }
  }

  function renderPage(state) {
    if (!pageEl) return;
    const { activeNavRoute, auditReport, selectedDate, availableDates, isAuditing } = state;
    if (activeNavRoute !== 'reports') return;

    const pageHash = JSON.stringify([activeNavRoute, auditReport, selectedDate, availableDates, isAuditing]);
    if (pageHash === lastPageHash) return;
    lastPageHash = pageHash;

    const dateLabel = auditReport?.date || selectedDate;
    const scoreVal = auditReport?.focus_score;
    const hasReport = Boolean(auditReport?.exists && auditReport?.report_markdown);
    const scoreBadge = scoreVal && scoreVal !== 'N/A'
      ? `<span class="focus-state-chip" style="color: var(--ok); border-color: rgba(63, 185, 80, 0.4); background: rgba(63, 185, 80, 0.1);">
           Focus Score: ${escapeHtml(String(scoreVal))}/10
         </span>`
      : '';

    const currentLiveDateStr = availableDates.length > 0 ? availableDates[0] : null;
    const historicalDates = availableDates.filter((d) => d !== 'today' && d !== currentLiveDateStr);
    let dateOptions = `<option value="today" ${selectedDate === 'today' ? 'selected' : ''}>Today (Live)</option>`;
    for (const d of historicalDates) {
      dateOptions += `<option value="${escapeHtml(d)}" ${selectedDate === d ? 'selected' : ''}>${escapeHtml(d)}</option>`;
    }

    const contentHtml = hasReport
      ? `<div class="drawer-body">${renderMarkdownBasic(auditReport.report_markdown)}</div>`
      : `<div class="reports-empty-state">
          <div class="reports-empty-icon">${renderIcon('file-text')}</div>
          <p style="font-size: 14px; font-weight: 500; color: var(--text-1);">No audit report recorded for ${escapeHtml(String(dateLabel))}</p>
          <p style="font-size: 12px; margin-top: 8px;">Run an audit to synthesize your tracked activity into an executive chronicle.</p>
          <div style="margin-top: 18px;">
            <button type="button" class="btn-primary-subtle" id="reportsEmptyAuditBtn" ${isAuditing ? 'disabled' : ''}>
              ${renderIcon(isAuditing ? 'refresh' : 'sparkles')}
              <span>${isAuditing ? 'Synthesizing...' : 'Audit now'}</span>
            </button>
          </div>
         </div>`;

    pageEl.innerHTML = `
      <section class="reports-page">
        <div class="reports-page-header">
          <div>
            <span class="section-eyebrow">Daily synthesis</span>
            <div class="reports-page-title-row">
              <h1>Reports</h1>
              ${scoreBadge}
            </div>
            <p>Executive chronicle for ${escapeHtml(String(dateLabel))}, generated from your local activity logs.</p>
          </div>
          <div class="reports-page-actions">
            <select class="reports-date-select" id="reportDateSelect" aria-label="Select report date">
              ${dateOptions}
            </select>
            ${hasReport ? `
              <button type="button" class="btn-ghost" id="reportPageCopyBtn" title="Copy raw markdown to clipboard">
                ${renderIcon('copy')}
                <span id="reportPageCopyText">Copy markdown</span>
              </button>
              <button type="button" class="btn-ghost" id="reportPageDownloadBtn" title="Download report as markdown file">
                ${renderIcon('download')}
                <span>Download .md</span>
              </button>
            ` : ''}
            <button type="button" class="btn-primary-subtle" id="reportPageAuditBtn" ${isAuditing ? 'disabled' : ''}>
              ${renderIcon(isAuditing ? 'refresh' : 'sparkles')}
              <span>${isAuditing ? 'Synthesizing...' : 'Audit now'}</span>
            </button>
          </div>
        </div>

        <article class="reports-article-card" aria-label="Executive chronicle report content">
          ${contentHtml}
        </article>
      </section>
    `;

    const dateSel = pageEl.querySelector('#reportDateSelect');
    if (dateSel) {
      dateSel.onchange = async (e) => {
        const newDate = e.target.value;
        store.setState({ selectedDate: newDate, activeCategoryFilter: null, activeAppFilter: null });
        try {
          const [status, timeline, audit] = await Promise.all([
            fetchStatus(newDate),
            fetchTimeline(newDate),
            fetchAuditReport(newDate),
          ]);
          store.setState({ statusData: status, timelineData: timeline, auditReport: audit });
        } catch (err) {
          store.showToast(`Failed to load ${newDate}`, 'danger');
        }
      };
    }

    const triggerAudit = () => document.getElementById('auditNowTopBtn')?.click();
    const auditBtn = pageEl.querySelector('#reportPageAuditBtn');
    if (auditBtn) auditBtn.onclick = triggerAudit;
    const emptyAuditBtn = pageEl.querySelector('#reportsEmptyAuditBtn');
    if (emptyAuditBtn) emptyAuditBtn.onclick = triggerAudit;

    bindReportActions(pageEl, auditReport, dateLabel, '#reportPageCopyBtn', '#reportPageCopyText', '#reportPageDownloadBtn');
  }

  function render(state) {
    renderDrawer(state);
    renderPage(state);
  }

  store.subscribe(render);
}
