/**
 * API client and Transport Adapter (Local vs Cloud).
 * Supports local REST/SSE when on localhost/127.0.0.1, and CloudTransport fallback.
 */

const isLocalHost = location.hostname === '127.0.0.1' || location.hostname === 'localhost';
// A LAN hostname still serves the local API. Cloud mode must be explicit.
export const TRANSPORT_MODE = document.documentElement.dataset.transport || 'local';

const API_BASE = '';

/**
 * Local Transport Implementation.
 */
class LocalTransport {
  async fetchStatus(dateStr = 'today', scope = {}) {
    const params = new URLSearchParams(Object.entries(scope).filter(([,v]) => v != null));
    if (dateStr && dateStr !== 'today') params.set('date', dateStr);
    const param = params.size ? `?${params}` : '';
    const res = await fetch(`${API_BASE}/api/v1/status${param}`);
    if (!res.ok) throw new Error(`Status fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchAvailableDates() {
    const res = await fetch(`${API_BASE}/api/v1/status/dates`);
    if (!res.ok) throw new Error(`Dates fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchTimeline(dateStr = 'today', scope = {}) {
    const endpoint = dateStr === 'today' ? '/api/v1/timeline/today' : `/api/v1/timeline/${dateStr}`;
    const params = new URLSearchParams(Object.entries(scope).filter(([,v]) => v != null));
    const res = await fetch(`${API_BASE}${endpoint}${params.size ? `?${params}` : ''}`);
    if (!res.ok) throw new Error(`Timeline fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchAuditReport(dateStr = 'today') {
    const endpoint = dateStr === 'today' ? '/api/v1/audit/today' : `/api/v1/audit/${dateStr}`;
    const res = await fetch(`${API_BASE}${endpoint}`);
    if (!res.ok) throw new Error(`Audit fetch failed: ${res.status}`);
    return await res.json();
  }

  async triggerManualAudit(previewId) {
    const res = await fetch(`${API_BASE}/api/v1/audit/trigger`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({preview_id:previewId}),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Audit trigger failed (${res.status})`);
    }
    return await res.json();
  }

  subscribeSSE(onMessage, onStatusChange) {
    let eventSource = null;
    let reconnectTimer = null;
    let hideTimer = null;
    let closed = false;

    function disconnect() {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
      if (eventSource) {
        eventSource.close();
        eventSource = null;
      }
    }

    function connect() {
      if (closed || document.hidden) return;
      if (eventSource) {
        eventSource.close();
      }

      if (onStatusChange) onStatusChange('connecting');
      eventSource = new EventSource(`${API_BASE}/api/v1/stream`);

      eventSource.onopen = () => {
        if (onStatusChange) onStatusChange('connected');
      };

      eventSource.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          if (onMessage) onMessage(payload);
        } catch (err) {
          console.warn('[SSE] JSON parse error:', err, event.data);
        }
      };

      eventSource.onerror = () => {
        disconnect();
        if (document.hidden || closed) return;
        if (onStatusChange) onStatusChange('connecting');
        reconnectTimer = setTimeout(connect, 3000);
      };
    }

    function handleVisibility() {
      if (closed) return;
      if (document.hidden) {
        clearTimeout(hideTimer);
        hideTimer = setTimeout(() => {
          if (document.hidden && !closed) {
            disconnect();
          }
        }, 2000);
      } else {
        clearTimeout(hideTimer);
        hideTimer = null;
        if (!eventSource) {
          connect();
        }
      }
    }

    document.addEventListener('visibilitychange', handleVisibility);
    if (!document.hidden) {
      connect();
    }

    return () => {
      closed = true;
      clearTimeout(hideTimer);
      document.removeEventListener('visibilitychange', handleVisibility);
      disconnect();
    };
  }
}

/**
 * Cloud Transport Implementation (Ready for Supabase queries).
 */
class CloudTransport {
  async fetchStatus() {
    throw new Error('Cloud dashboard transport is not configured. Connect to your local tracker.');
  }

  async fetchAvailableDates() {
    return ['today'];
  }

  async fetchTimeline() {
    return { phases: [], total_items: 0 };
  }

  async fetchAuditReport() {
    return { exists: false };
  }

  async triggerManualAudit() {
    throw new Error('Manual audit synthesis requires local tracker daemon');
  }

  subscribeSSE(onMessage, onStatusChange) {
    if (onStatusChange) onStatusChange('connected');
    return () => {};
  }
}

// Active transport instance
const activeTransport = TRANSPORT_MODE === 'local' ? new LocalTransport() : new CloudTransport();

export const fetchStatus = (d = 'today', scope = {}) => activeTransport.fetchStatus(d, scope);
export const fetchAvailableDates = () => activeTransport.fetchAvailableDates();
export const fetchTimeline = (d, scope = {}) => activeTransport.fetchTimeline(d, scope);
export const fetchAuditReport = (d) => activeTransport.fetchAuditReport(d);
export const triggerManualAudit = previewId => activeTransport.triggerManualAudit(previewId);
export const subscribeSSE = (onMsg, onStat) => activeTransport.subscribeSSE(onMsg, onStat);
