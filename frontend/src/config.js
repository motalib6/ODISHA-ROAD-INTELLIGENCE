/**
 * Central frontend config from environment variables (see frontend/.env.example).
 *
 * No API key is required to run the app: routing (OSRM) and geocoding
 * (Nominatim) are free OpenStreetMap services. Optional keys only enable
 * extra features; when absent the UI must say "Not configured" honestly.
 *
 * SECURITY: every VITE_* value is public (shipped to the browser).
 * Secret keys (AI, SMS, payment, database) belong in the backend .env only.
 */
export const config = {
  /**
   * Backend API base URL. Production defaults to the live Render backend;
   * dev defaults to localhost. Override with VITE_API_BASE_URL.
   * If the backend is asleep/unreachable, callers fall back to OSRM + demo.
   */
  apiBaseUrl:
    import.meta.env.VITE_API_BASE_URL ||
    (import.meta.env.PROD
      ? 'https://odisha-road-intelligence.onrender.com/api/v1'
      : 'http://localhost:8000/api/v1'),
  /** Map tiles; default OpenStreetMap (free, no key). */
  mapTileUrl:
    import.meta.env.VITE_MAP_TILE_URL ||
    'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  /** Optional live-traffic key (TomTom/HERE free tier). Public — restrict by domain. */
  trafficApiKey: import.meta.env.VITE_TRAFFIC_API_KEY || '',
};

export const integrationStatus = [
  {
    name: 'Routing (OSRM / OpenStreetMap)',
    configured: true,
    detail: 'Live, free, no API key needed',
  },
  {
    name: 'Geocoding (Nominatim / OpenStreetMap)',
    configured: true,
    detail: 'Live, free, no API key needed',
  },
  {
    name: 'Backend API',
    configured: Boolean(config.apiBaseUrl),
    detail: 'Live Render backend (OSRM fallback if asleep/unreachable)',
  },
  {
    name: 'Live traffic data (TomTom/HERE)',
    configured: Boolean(config.trafficApiKey),
    detail: config.trafficApiKey
      ? 'Key configured (VITE_TRAFFIC_API_KEY)'
      : 'Not configured — free tier key optional',
  },
  {
    name: 'AI chat / SMS alerts',
    configured: false,
    detail: 'Backend-only keys (AI_API_KEY / SMS_API_KEY) — not configured',
  },
];

export default config;
