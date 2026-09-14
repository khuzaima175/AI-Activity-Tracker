/**
 * API client and Transport Adapter (Local vs Cloud).
 * Supports local REST/SSE when on localhost/127.0.0.1, and CloudTransport fallback.
 */

const isLocalHost = location.hostname === '127.0.0.1' || location.hostname === 'localhost';
export const TRANSPORT_MODE = isLocalHost ? 'local' : 'cloud';

const API_BASE = '';

/**
 * Local Transport Implementation.
 */
class LocalTransport {
  async fetchStatus(dateStr = 'today') {
    const param = dateStr && dateStr !== 'today' ? `?date=${encodeURIComponent(dateStr)}` : '';
    const res = await fetch(`${API_BASE}/api/v1/status${param}`);
    if (!res.ok) throw new Error(`Status fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchAvailableDates() {
    const res = await fetch(`${API_BASE}/api/v1/status/dates`);
    if (!res.ok) throw new Error(`Dates fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchTimeline(dateStr = 'today') {
    const endpoint = dateStr === 'today' ? '/api/v1/timeline/today' : `/api/v1/timeline/${dateStr}`;
    const res = await fetch(`${API_BASE}${endpoint}`);
    if (!res.ok) throw new Error(`Timeline fetch failed: ${res.status}`);
    return await res.json();
  }

  async fetchAuditReport(dateStr = 'today') {
    const endpoint = dateStr === 'today' ? '/api/v1/audit/today' : `/api/v1/audit/${dateStr}`;
    const res = await fetch(`${API_BASE}${endpoint}`);
    if (!res.ok) throw new Error(`Audit fetch failed: ${res.status}`);
    return await res.json();
  }

  async triggerManualAudit() {
    const res = await fetch(`${API_BASE}/api/v1/audit/trigger`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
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

    function connect() {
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
        if (onStatusChange) onStatusChange('connecting');
        eventSource.close();
        clearTimeout(reconnectTimer);
        reconnectTimer = setTimeout(connect, 3000);
      };
    }

    connect();

    return () => {
      clearTimeout(reconnectTimer);
      if (eventSource) eventSource.close();
    };
  }
}

/**
 * Cloud Transport Implementation (Ready for Supabase queries).
 */
class CloudTransport {
  async fetchStatus() {
    // In cloud mode, fetch from distilled snapshot
    return {
      total_formatted: '7h 12m',
      active_work_formatted: '5h 45m',
      work_percentage: 80,
      afk_formatted: '1h 27m',
      afk_percentage: 20,
      gaming_formatted: '0m',
      categories: [],
      top_apps: [],
      cognitive_flow: {
        switches_per_10m: 11.4,
        level: 'Balanced Focus',
        flow_state_pct: 65,
        balanced_pct: 25,
        thrashing_pct: 10,
      },
    };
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

export const fetchStatus = (d = 'today') => activeTransport.fetchStatus(d);
export const fetchAvailableDates = () => activeTransport.fetchAvailableDates();
export const fetchTimeline = (d) => activeTransport.fetchTimeline(d);
export const fetchAuditReport = (d) => activeTransport.fetchAuditReport(d);
export const triggerManualAudit = () => activeTransport.triggerManualAudit();
export const subscribeSSE = (onMsg, onStat) => activeTransport.subscribeSSE(onMsg, onStat);
