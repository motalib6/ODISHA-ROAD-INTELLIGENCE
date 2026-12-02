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
    const response = await apiClient.post('/routes/intelligence/plan', payload, {
      timeout: 12000,
    });
    return response.data;
  },

  getSmartRouteHistory: async (params = {}) => {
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
