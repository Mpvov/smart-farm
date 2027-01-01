const API_BASE = '/api/v1';

export interface LiveTelemetryPacket {
  zone_id: number;
  metric: string;
  value: number;
  timestamp: string;
}

function getStoredAccessToken(): string | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage.getItem('sf_access_token') : null;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const token = getStoredAccessToken();
  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });

  if (!res.ok) {
    if (res.status === 401 && !endpoint.startsWith('/auth/login') && typeof window !== 'undefined') {
      window.dispatchEvent(new Event('sf:unauthorized'));
    }
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || errorData.message || `HTTP error ${res.status}`);
  }

  return res.json();
}

export async function apiDownload(endpoint: string, fallbackFilename: string): Promise<void> {
  const token = getStoredAccessToken();
  const res = await fetch(`${API_BASE}${endpoint}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });

  if (!res.ok) {
    if (res.status === 401 && typeof window !== 'undefined') {
      window.dispatchEvent(new Event('sf:unauthorized'));
    }
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || errorData.message || `HTTP error ${res.status}`);
  }

  const disposition = res.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

// PROTOTYPE transport (xem docs/decisions/0001-tech-stack.md): SSE tam thoi ho tro UI/UX;
// chua chot giao thuc realtime chinh thuc. Khi doi sang WebSocket/MQTT/Polling chi thay ham nay.
export function subscribeZoneTelemetry(
  zoneId: number,
  onPacket: (packet: LiveTelemetryPacket) => void
): () => void {
  const token = getStoredAccessToken();
  const query = token ? `?token=${encodeURIComponent(token)}` : '';
  const eventSource = new EventSource(`${API_BASE}/zones/${zoneId}/telemetry/stream${query}`);

  eventSource.addEventListener('telemetry', (e) => {
    try {
      const data = JSON.parse((e as MessageEvent).data) as LiveTelemetryPacket;
      onPacket(data);
    } catch (err) {
      console.error('Realtime stream parse error', err);
    }
  });

  return () => {
    eventSource.close();
  };
}
