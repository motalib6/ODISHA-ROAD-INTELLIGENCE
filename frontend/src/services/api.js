import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 4500,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Helper to call backend API and fall back cleanly to clearly labeled synthetic mock data
 * when the backend service is offline during pilot demos.
 */
async function withMockFallback(requestFn, mockFallbackData) {
  try {
    const response = await requestFn();
    return {
      data: response.data,
      isMock: false,
    };
  } catch {
    return {
      data: mockFallbackData,
      isMock: true,
    };
  }
}


/**
 * Live routing via public OSRM (OpenStreetMap). Real road-network routes,
 * distance and duration; no live-traffic/congestion data, labelled as such.
 */
async function planRouteWithOsrm(payload = {}) {
  const { origin_lat, origin_lng, destination_lat, destination_lng } = payload;
  const coords = `${origin_lng},${origin_lat};${destination_lng},${destination_lat}`;
  const url =
    `https://router.project-osrm.org/route/v1/driving/${coords}` +
    '?overview=full&geometries=geojson&alternatives=3&steps=false';
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  let data;
  try {
    const res = await fetch(url, { signal: controller.signal });
    if (!res.ok) throw new Error(`OSRM routing failed (HTTP ${res.status})`);
    data = await res.json();
  } catch (err) {
    throw new Error(
      err?.name === 'AbortError'
        ? 'Live routing timed out. Check your connection and retry.'
        : 'Live routing (OSRM) is unreachable right now. Please retry.'
    );
  } finally {
    clearTimeout(timer);
  }
  if (data.code !== 'Ok' || !Array.isArray(data.routes) || data.routes.length === 0) {
    throw new Error('No road route found between these points (OSRM).');
  }
  const routes = data.routes
    .map((r, i) => ({
      route_id: `osrm-${i + 1}`,
      name: i === 0 ? 'Fastest route (OSRM)' : `Alternative ${i} (OSRM)`,
      distance_km: r.distance / 1000,
      estimated_duration_minutes: r.duration / 60,
      congestion_level: 'No live traffic data',
      congested_segments_count: 0,
      congested_segments: [],
      geometry: r.geometry,
      is_demo_congestion: false,
      recommendation_reason:
        i === 0
          ? 'Shortest travel time on the real OpenStreetMap road network (OSRM). Congestion not included.'
          : 'Alternative road-network route from OSRM. Congestion not included.',
    }))
    .sort((a, b) => a.estimated_duration_minutes - b.estimated_duration_minutes);
  return {
    recommended_route: routes[0],
    alternatives: routes.slice(1),
    routing_provider: 'Live routing: OpenStreetMap / OSRM',
    osrm_notice:
      'Live routes, distance and duration from OpenStreetMap (OSRM). OSRM has no live traffic data, so congestion is not shown for these routes.',
    is_demo_congestion: false,
  };
}

/** Geocode a place name via Nominatim (OpenStreetMap). Returns {lat,lng,label} or null. */
export async function geocodePlace(query) {
  if (!query?.trim()) return null;
  const url =
    'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' +
    encodeURIComponent(query);
  const res = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!res.ok) return null;
  const results = await res.json();
  if (!results?.length) return null;
  return {
    lat: Number(results[0].lat),
    lng: Number(results[0].lon),
    label: results[0].display_name,
  };
}

export const trafficApi = {
  getOverview: (corridor = 'bhubaneswar-primary', mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/overview', { params: { corridor } }),
      mockFallback
    ),

  getLiveTraffic: (corridor = 'bhubaneswar-primary', mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/traffic/live', { params: { corridor } }),
      mockFallback
    ),

  getCameras: (filters = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/cameras', { params: filters }),
      mockFallback
    ),

  getPredictions: (params = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/predictions', { params }),
      mockFallback
    ),

  getAccidents: (params = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/accidents', { params }),
      mockFallback
    ),

  verifyAccident: (incidentId, payload = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.post(`/accidents/${incidentId}/verify`, payload),
      mockFallback || { id: incidentId, status: 'verified', ...payload }
    ),

  rejectAccident: (incidentId, payload = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.post(`/accidents/${incidentId}/reject`, payload),
      mockFallback || { id: incidentId, status: 'rejected', ...payload }
    ),

  planRoutes: (payload = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.post('/routes/plan', payload),
      mockFallback
    ),

  planSmartRoute: async (payload) => {
    // Only call the backend when a real API URL is configured. In production
    // without VITE_API_BASE_URL the default localhost backend is unreachable,
    // so go straight to live OSRM routing instead of timing out.
    if (import.meta.env.VITE_API_BASE_URL) {
      try {
        const response = await apiClient.post('/routes/intelligence/plan', payload, {
          timeout: 6000,
        });
        return response.data;
      } catch {
        // fall through to live OSRM routing
      }
    }
    return planRouteWithOsrm(payload);
  },

  getSmartRouteHistory: async (params = {}) => {
    if (!import.meta.env.VITE_API_BASE_URL) return [];
    const response = await apiClient.get('/routes/intelligence/history', {
      params,
      timeout: 6000,
    });
    return response.data;
  },

  getEmergencyQueue: (mockFallback = null) =>
    withMockFallback(() => apiClient.get('/emergency/queue'), mockFallback),

  dispatchEmergencyUnit: (payload = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.post('/emergency/dispatch', payload),
      mockFallback || { dispatched: true, ...payload }
    ),

  getAnalytics: (params = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.get('/analytics', { params }),
      mockFallback
    ),

  getSettings: (mockFallback = null) =>
    withMockFallback(() => apiClient.get('/settings'), mockFallback),

  saveSettings: (payload = {}, mockFallback = null) =>
    withMockFallback(
      () => apiClient.put('/settings', payload),
      mockFallback || { saved: true, ...payload }
    ),
};

export const planSmartRoute = (payload) => trafficApi.planSmartRoute(payload);
export const getSmartRouteHistory = (params = {}) =>
  trafficApi.getSmartRouteHistory(params);

export default apiClient;
