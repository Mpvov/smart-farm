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

// ==========================================
// Admin CRUD API Helpers (Task 1.5)
// ==========================================
export function updateUser(
  userId: number,
  payload: { full_name?: string; role?: 'ADMIN' | 'OPERATOR'; assigned_farm_ids?: number[] }
) {
  return apiFetch<{ success: boolean; data: { id: number; assigned_farm_ids: number[] }; message?: string }>(
    `/users/${userId}`,
    { method: 'PUT', body: JSON.stringify(payload) }
  );
}

export function updateUserStatus(userId: number, is_active: boolean) {
  return apiFetch<{ success: boolean; data: { id: number; is_active: number }; message?: string }>(
    `/users/${userId}/status`,
    { method: 'PATCH', body: JSON.stringify({ is_active }) }
  );
}

export function updateFarm(
  farmId: number,
  payload: { name?: string; location?: string; total_area?: number }
) {
  return apiFetch<{
    success: boolean;
    data: { id: number; name: string; location: string; total_area: number };
    message?: string;
  }>(`/farms/${farmId}`, { method: 'PUT', body: JSON.stringify(payload) });
}

export function deleteFarm(farmId: number) {
  return apiFetch<{ success: boolean; message?: string }>(`/farms/${farmId}`, { method: 'DELETE' });
}

export function updateZone(
  zoneId: number,
  payload: { name?: string; crop_type?: string; area_m2?: number; description?: string }
) {
  return apiFetch<{
    success: boolean;
    data: { id: number; farm_id: number; name: string; crop_type: string; area_m2: number; description?: string };
    message?: string;
  }>(`/zones/${zoneId}`, { method: 'PUT', body: JSON.stringify(payload) });
}

export function deleteZone(zoneId: number) {
  return apiFetch<{ success: boolean; message?: string }>(`/zones/${zoneId}`, { method: 'DELETE' });
}

export function updateDevice(
  deviceId: number,
  payload: {
    name?: string;
    type?: 'SENSOR' | 'ACTUATOR';
    metrics?: string[];
    zone_id?: number;
    is_simulated?: boolean;
    status?: 'ONLINE' | 'OFFLINE';
  }
) {
  return apiFetch<{
    success: boolean;
    data: {
      id: number;
      hardware_uid: string;
      name: string;
      type: 'SENSOR' | 'ACTUATOR';
      metrics: string[];
      zone_id: number;
      status: 'ONLINE' | 'OFFLINE';
      is_simulated: number;
    };
    message?: string;
  }>(`/devices/${deviceId}`, { method: 'PUT', body: JSON.stringify(payload) });
}

export function deleteDevice(deviceId: number) {
  return apiFetch<{ success: boolean; message?: string }>(`/devices/${deviceId}`, { method: 'DELETE' });
}

export function updateSchedule(
  scheduleId: number,
  payload: {
    device_id?: number;
    start_time?: string;
    duration_minutes?: number;
    days_of_week?: number[];
    is_active?: boolean;
  }
) {
  return apiFetch<{
    success: boolean;
    data: {
      id: number;
      zone_id: number;
      device_id: number;
      device_name: string;
      start_time: string;
      duration_minutes: number;
      days_of_week: number[];
      is_active: boolean;
    };
    message?: string;
  }>(`/schedules/${scheduleId}`, { method: 'PUT', body: JSON.stringify(payload) });
}

export function deleteSchedule(scheduleId: number) {
  return apiFetch<{ success: boolean; message?: string }>(`/schedules/${scheduleId}`, { method: 'DELETE' });
}
