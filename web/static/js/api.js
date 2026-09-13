/**
 * API client and Server-Sent Events (SSE) subscriber.
 */

const API_BASE = '';

export async function fetchStatus() {
  const res = await fetch(`${API_BASE}/api/v1/status`);
  if (!res.ok) throw new Error(`Status fetch failed: ${res.status}`);
  return await res.json();
}

export async function fetchAvailableDates() {
  const res = await fetch(`${API_BASE}/api/v1/status/dates`);
  if (!res.ok) throw new Error(`Dates fetch failed: ${res.status}`);
  return await res.json();
}

export async function fetchTimeline(dateStr = 'today') {
  const endpoint = dateStr === 'today' ? '/api/v1/timeline/today' : `/api/v1/timeline/${dateStr}`;
  const res = await fetch(`${API_BASE}${endpoint}`);
  if (!res.ok) throw new Error(`Timeline fetch failed: ${res.status}`);
  return await res.json();
}

export async function fetchAuditReport(dateStr = 'today') {
  const endpoint = dateStr === 'today' ? '/api/v1/audit/today' : `/api/v1/audit/${dateStr}`;
  const res = await fetch(`${API_BASE}${endpoint}`);
  if (!res.ok) throw new Error(`Audit fetch failed: ${res.status}`);
  return await res.json();
}

export async function triggerManualAudit() {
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

/**
 * Connect to SSE live stream with resilient automatic reconnect.
 */
export function subscribeSSE(onMessage, onStatusChange) {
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
        console.warn('[SSE] Parse error:', err, event.data);
      }
    };

    eventSource.onerror = () => {
      if (onStatusChange) onStatusChange('disconnected');
      eventSource.close();
      clearTimeout(reconnectTimer);
      // Attempt reconnect after 3 seconds
      reconnectTimer = setTimeout(connect, 3000);
    };
  }

  connect();

  return () => {
    clearTimeout(reconnectTimer);
    if (eventSource) eventSource.close();
  };
}
