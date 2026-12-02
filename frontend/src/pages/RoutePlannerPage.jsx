import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowUpDown,
  CheckCircle2,
  Clock,
  History,
  Info,
  MapPin,
  Navigation,
  RefreshCw,
  Route as RouteIcon,
  ShieldCheck,
} from 'lucide-react';
import RouteMap from '../components/RouteMap';
import { getSmartRouteHistory, planSmartRoute } from '../services/api';

const PRESET_CORRIDORS = [
  {
    id: 'bhubaneswar-cuttack',
    label: 'Master Canteen → Cuttack Badambadi',
    origin: { lat: 20.2689, lng: 85.8432, label: 'Master Canteen Square, BBSR' },
    destination: { lat: 20.4625, lng: 85.883, label: 'Badambadi Bus Stand, Cuttack' },
  },
  {
    id: 'nh16-bypass',
    label: 'Khandagiri → Rasulgarh (NH-16)',
    origin: { lat: 20.2569, lng: 85.7792, label: 'Khandagiri Square' },
    destination: { lat: 20.2952, lng: 85.8626, label: 'Rasulgarh Square' },
  },
  {
    id: 'jaydev-aiims',
    label: 'Jaydev Vihar → AIIMS Bhubaneswar',
    origin: { lat: 20.2996, lng: 85.8245, label: 'Jaydev Vihar' },
    destination: { lat: 20.2314, lng: 85.7751, label: 'AIIMS Bhubaneswar' },
  },
];

const DEFAULT_OSRM_NOTICE =
  'OSRM provides road routing only, not live traffic information.';

function normalizeHistoryResponse(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.items)) return payload.items;
  if (Array.isArray(payload?.history)) return payload.history;
  if (Array.isArray(payload?.searches)) return payload.searches;
  return [];
}

function getCongestionBadgeClasses(level) {
  const normalized = String(level || '').toUpperCase();
  if (normalized === 'HIGH') {
    return 'bg-error-container text-on-error-container';
  }
  if (normalized === 'MEDIUM' || normalized === 'MODERATE') {
    return 'bg-tertiary-container text-on-tertiary-container';
  }
  return 'bg-secondary-container text-on-secondary-container';
}

export default function RoutePlannerPage() {
  const [originLat, setOriginLat] = useState('20.2689');
  const [originLng, setOriginLng] = useState('85.8432');
  const [originLabel, setOriginLabel] = useState('Master Canteen Square, BBSR');

  const [destLat, setDestLat] = useState('20.4625');
  const [destLng, setDestLng] = useState('85.8830');
  const [destLabel, setDestLabel] = useState('Badambadi Bus Stand, Cuttack');

  const [pickMode, setPickMode] = useState('origin');
  const [showCongestedSegments, setShowCongestedSegments] = useState(true);

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [planResponse, setPlanResponse] = useState(null);
  const [selectedRouteId, setSelectedRouteId] = useState(null);

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const originCoord = useMemo(
    () => ({
      lat: Number(originLat),
      lng: Number(originLng),
      label: originLabel,
    }),
    [originLat, originLng, originLabel]
  );

  const destinationCoord = useMemo(
    () => ({
      lat: Number(destLat),
      lng: Number(destLng),
      label: destLabel,
    }),
    [destLat, destLng, destLabel]
  );

  const routes = useMemo(() => {
    if (!planResponse) return [];
    const list = [];
    const seen = new Set();
    if (planResponse.recommended_route) {
      const rec = { ...planResponse.recommended_route, is_recommended: true };
      list.push(rec);
      seen.add(rec.route_id);
    }
    if (Array.isArray(planResponse.alternatives)) {
      planResponse.alternatives.forEach((alt) => {
        if (alt && !seen.has(alt.route_id)) {
          list.push(alt);
          seen.add(alt.route_id);
        }
      });
    }
    return list;
  }, [planResponse]);

  const fetchHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const res = await getSmartRouteHistory({ limit: 10 });
      setHistory(normalizeHistoryResponse(res));
    } catch {
      // History is non-blocking if backend is offline
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const executePlanRoute = useCallback(
    async (oLat, oLng, dLat, dLng, oLabel, dLabel) => {
      if (
        !Number.isFinite(oLat) ||
        !Number.isFinite(oLng) ||
        !Number.isFinite(dLat) ||
        !Number.isFinite(dLng)
      ) {
        setErrorMsg('Please enter valid numeric latitude and longitude coordinates.');
        return;
      }

      setLoading(true);
      setErrorMsg(null);
      try {
        const data = await planSmartRoute({
          origin_lat: oLat,
          origin_lng: oLng,
          destination_lat: dLat,
          destination_lng: dLng,
          origin_label: oLabel || undefined,
          destination_label: dLabel || undefined,
          corridor: 'bhubaneswar-cuttack',
        });
        setPlanResponse(data);
        setSelectedRouteId(
          data?.recommended_route?.route_id || data?.alternatives?.[0]?.route_id || null
        );
        fetchHistory();
      } catch (err) {
        const detail =
          err?.response?.data?.detail ||
          err?.message ||
          'Unable to reach Smart Route Intelligence API.';
        setErrorMsg(typeof detail === 'string' ? detail : JSON.stringify(detail));
      } finally {
        setLoading(false);
      }
    },
    [fetchHistory]
  );

  useEffect(() => {
    fetchHistory();
    executePlanRoute(
      Number(originLat),
      Number(originLng),
      Number(destLat),
      Number(destLng),
      originLabel,
      destLabel
    );
    // Run once on initial mount with default Bhubaneswar-Cuttack coordinates
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleMapClick = ({ lat, lng, mode }) => {
    if (mode === 'destination') {
      setDestLat(String(lat));
      setDestLng(String(lng));
      setDestLabel(`Map Pin (${lat.toFixed(4)}, ${lng.toFixed(4)})`);
    } else {
      setOriginLat(String(lat));
      setOriginLng(String(lng));
      setOriginLabel(`Map Pin (${lat.toFixed(4)}, ${lng.toFixed(4)})`);
      setPickMode('destination');
    }
  };

  const handleSwap = () => {
    setOriginLat(destLat);
    setOriginLng(destLng);
    setOriginLabel(destLabel);
    setDestLat(originLat);
    setDestLng(originLng);
    setDestLabel(originLabel);
  };

  const handlePreset = (preset) => {
    setOriginLat(String(preset.origin.lat));
    setOriginLng(String(preset.origin.lng));
    setOriginLabel(preset.origin.label);
    setDestLat(String(preset.destination.lat));
    setDestLng(String(preset.destination.lng));
    setDestLabel(preset.destination.label);
    executePlanRoute(
      preset.origin.lat,
      preset.origin.lng,
      preset.destination.lat,
      preset.destination.lng,
      preset.origin.label,
      preset.destination.label
    );
  };

  const handleLoadHistoryItem = (item) => {
    const oLat = item.origin?.lat ?? item.origin_lat;
    const oLng = item.origin?.lng ?? item.origin_lng;
    const dLat = item.destination?.lat ?? item.destination_lat;
    const dLng = item.destination?.lng ?? item.destination_lng;
    const oLbl = item.origin?.label ?? item.origin_label ?? 'Origin';
    const dLbl = item.destination?.label ?? item.destination_label ?? 'Destination';

    if (oLat == null || oLng == null || dLat == null || dLng == null) return;
    setOriginLat(String(oLat));
    setOriginLng(String(oLng));
    setOriginLabel(oLbl);
    setDestLat(String(dLat));
    setDestLng(String(dLng));
    setDestLabel(dLbl);
    executePlanRoute(Number(oLat), Number(oLng), Number(dLat), Number(dLng), oLbl, dLbl);
  };

  const osrmNotice = planResponse?.osrm_notice || DEFAULT_OSRM_NOTICE;
  const isDemoCongestion = Boolean(planResponse?.is_demo_congestion);

  return (
    <div className="flex flex-col w-full gap-space-lg">
      {/* Header */}
      <div className="flex flex-col gap-space-sm">
        <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-space-md">
          <div className="flex flex-col gap-space-xs">
            <div className="flex items-center gap-space-sm flex-wrap">
              <span className="px-space-xs py-0.5 rounded bg-primary/10 text-primary font-telemetry-sm text-telemetry-sm uppercase tracking-wider">
                OSRM + Congestion Intelligence
              </span>
              {isDemoCongestion && (
                <span className="px-space-xs py-0.5 rounded bg-tertiary-container text-on-tertiary-container font-badge-label text-badge-label uppercase tracking-wider">
                  DEMO
                </span>
              )}
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                Provider: {planResponse?.routing_provider || 'OSRM (OpenStreetMap)'}
              </span>
            </div>
            <h1 className="font-headline-xl text-headline-xl text-on-surface tracking-tight">
              Smart Route Intelligence &amp; Congestion Planner
            </h1>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-4xl">
              Compare OSRM road-network alternatives across the Bhubaneswar–Cuttack corridor,
              inspect high-congestion segments, and select the lowest-congestion route.
            </p>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() =>
              executePlanRoute(
                Number(originLat),
                Number(originLng),
                Number(destLat),
                Number(destLng),
                originLabel,
                destLabel
              )
            }
            className="flex items-center gap-space-xs px-space-md py-space-sm rounded-xl bg-primary text-on-primary font-headline-md text-headline-md shadow-[0_0_24px_rgba(76,215,245,0.35)] hover:shadow-[0_0_32px_rgba(76,215,245,0.55)] disabled:opacity-60 transition-all self-start xl:self-auto"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>{loading ? 'Planning Routes...' : 'Plan Smart Route'}</span>
          </button>
        </div>

        {/* OSRM Road Routing Only Notice + DEMO indicator */}
        <div className="flex items-center gap-space-sm px-space-md py-space-xs rounded-xl bg-surface-container-low/80 backdrop-blur-md shadow-sm flex-wrap">
          <ShieldCheck className="w-4 h-4 text-tertiary shrink-0" />
          <p className="font-telemetry-sm text-telemetry-sm text-on-surface-variant flex-1">
            <span className="text-tertiary font-semibold uppercase">Routing Notice:</span>{' '}
            {osrmNotice}
          </p>
          {isDemoCongestion && (
            <span className="px-2 py-0.5 rounded bg-tertiary-container text-on-tertiary-container font-badge-label text-badge-label uppercase">
              DEMO Congestion Data
            </span>
          )}
        </div>

        {errorMsg && (
          <div className="flex items-center gap-2 px-space-md py-space-xs rounded-xl bg-error-container text-on-error-container font-telemetry-sm text-telemetry-sm">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Main Split: Left Map + History, Right Coordinates & Route Comparison Cards */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-space-lg">
        {/* LEFT COLUMN */}
        <div className="xl:col-span-7 flex flex-col gap-space-md">
          <div className="rounded-2xl bg-surface-container-high/70 backdrop-blur-xl shadow-xl p-space-sm flex flex-col gap-space-sm">
            {/* Map Controls */}
            <div className="flex flex-wrap items-center justify-between gap-space-xs px-1">
              <div className="flex items-center gap-space-xs flex-wrap">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
                  Map Click Mode:
                </span>
                <button
                  type="button"
                  onClick={() => setPickMode('origin')}
                  className={`px-space-sm py-1 rounded-lg font-telemetry-sm text-telemetry-sm transition-colors ${
                    pickMode === 'origin'
                      ? 'bg-primary text-on-primary font-semibold'
                      : 'bg-surface-container-low text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  Set Origin
                </button>
                <button
                  type="button"
                  onClick={() => setPickMode('destination')}
                  className={`px-space-sm py-1 rounded-lg font-telemetry-sm text-telemetry-sm transition-colors ${
                    pickMode === 'destination'
                      ? 'bg-secondary text-on-secondary font-semibold'
                      : 'bg-surface-container-low text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  Set Destination
                </button>
              </div>

              <label className="flex items-center gap-1.5 px-2 py-1 rounded-lg bg-surface-container-low text-on-surface text-telemetry-sm font-telemetry-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={showCongestedSegments}
                  onChange={(e) => setShowCongestedSegments(e.target.checked)}
                  className="accent-error rounded"
                />
                <span>Highlight Congested Segments</span>
              </label>
            </div>

            <RouteMap
              origin={originCoord}
              destination={destinationCoord}
              routes={routes}
              selectedRouteId={selectedRouteId}
              pickMode={pickMode}
              onMapClick={handleMapClick}
              onSelectRoute={setSelectedRouteId}
              showCongestedSegments={showCongestedSegments}
              className="w-full h-[540px]"
            />

            {/* Map Legend */}
            <div className="flex flex-wrap items-center justify-between gap-space-sm px-1 pt-1 font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <div className="flex flex-wrap items-center gap-space-md">
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-5 rounded-full bg-emerald-500" />
                  Recommended Route
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-5 rounded-full bg-slate-500" />
                  Alternative Route
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-5 rounded-full bg-red-500" />
                  High Congestion
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-5 rounded-full bg-amber-500" />
                  Medium Congestion
                </span>
              </div>
              <span>Click any map point or route segment for details</span>
            </div>
          </div>

          {/* Route Search History */}
          <div className="p-space-md rounded-2xl bg-surface-container-high/70 backdrop-blur-xl shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="w-4 h-4 text-primary" />
                <h2 className="font-headline-md text-headline-md text-on-surface">
                  Route Search History
                </h2>
              </div>
              <button
                type="button"
                onClick={fetchHistory}
                disabled={historyLoading}
                className="font-telemetry-sm text-telemetry-sm text-primary hover:underline"
              >
                {historyLoading ? 'Refreshing...' : 'Refresh'}
              </button>
            </div>

            {history.length === 0 ? (
              <p className="font-body-sm text-body-sm text-on-surface-variant">
                No recent route intelligence searches recorded yet.
              </p>
            ) : (
              <div className="flex flex-col gap-space-xs max-h-64 overflow-y-auto pr-1">
                {history.map((item, idx) => {
                  const key = item.search_id || item.id || idx;
                  const oLbl =
                    item.origin?.label ||
                    item.origin_label ||
                    `${item.origin?.lat ?? item.origin_lat ?? '?'}, ${
                      item.origin?.lng ?? item.origin_lng ?? '?'
                    }`;
                  const dLbl =
                    item.destination?.label ||
                    item.destination_label ||
                    `${item.destination?.lat ?? item.destination_lat ?? '?'}, ${
                      item.destination?.lng ?? item.destination_lng ?? '?'
                    }`;
                  const recId =
                    item.recommended_route_id || item.recommended_route?.route_id;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => handleLoadHistoryItem(item)}
                      className="flex items-center justify-between gap-space-sm p-space-xs rounded-xl bg-surface-container-low/80 hover:bg-surface-container-low text-left transition-colors"
                    >
                      <div className="flex flex-col min-w-0">
                        <span className="font-title-sm text-title-sm text-on-surface truncate">
                          {oLbl} → {dLbl}
                        </span>
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant flex items-center gap-2">
                          {recId && <span>Recommended: {recId}</span>}
                          {item.created_at && (
                            <span className="flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              {new Date(item.created_at).toLocaleString()}
                            </span>
                          )}
                        </span>
                      </div>
                      {item.is_demo_congestion && (
                        <span className="px-1.5 py-0.5 rounded bg-tertiary-container text-on-tertiary-container font-badge-label text-badge-label uppercase shrink-0">
                          DEMO
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT COLUMN: Coordinate Form + Route Comparison Cards */}
        <div className="xl:col-span-5 flex flex-col gap-space-md">
          {/* Coordinate Input Console */}
          <div className="p-space-md rounded-2xl bg-surface-container-high/70 backdrop-blur-xl shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <span className="font-badge-label text-badge-label text-primary uppercase tracking-wider">
                Origin &amp; Destination Coordinates
              </span>
              <button
                type="button"
                onClick={handleSwap}
                className="flex items-center gap-1 px-2 py-1 rounded-lg bg-surface-container-low text-primary font-telemetry-sm text-telemetry-sm hover:text-on-surface"
              >
                <ArrowUpDown className="w-3.5 h-3.5" />
                <span>Swap</span>
              </button>
            </div>

            {/* Quick Corridor Presets */}
            <div className="flex flex-wrap gap-1.5">
              {PRESET_CORRIDORS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => handlePreset(preset)}
                  className="px-2 py-1 rounded-lg bg-surface-container-low hover:bg-surface-container text-on-surface-variant hover:text-on-surface font-telemetry-sm text-telemetry-sm transition-colors"
                >
                  {preset.label}
                </button>
              ))}
            </div>

            {/* Origin Inputs */}
            <div className="p-space-xs rounded-xl bg-surface-container-low/90 flex flex-col gap-1.5">
              <div className="flex items-center gap-1.5 text-primary font-badge-label text-badge-label uppercase">
                <Navigation className="w-3.5 h-3.5" />
                <span>Origin</span>
              </div>
              <input
                type="text"
                value={originLabel}
                onChange={(e) => setOriginLabel(e.target.value)}
                placeholder="Origin label (optional)"
                aria-label="Origin Label"
                className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-body-sm text-body-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <div className="grid grid-cols-2 gap-2">
                <label className="flex flex-col gap-0.5">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Latitude
                  </span>
                  <input
                    type="number"
                    step="0.0001"
                    value={originLat}
                    onChange={(e) => setOriginLat(e.target.value)}
                    aria-label="Origin Latitude"
                    className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-telemetry-sm text-telemetry-sm focus:outline-none focus:ring-1 focus:ring-primary"
                  />
                </label>
                <label className="flex flex-col gap-0.5">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Longitude
                  </span>
                  <input
                    type="number"
                    step="0.0001"
                    value={originLng}
                    onChange={(e) => setOriginLng(e.target.value)}
                    aria-label="Origin Longitude"
                    className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-telemetry-sm text-telemetry-sm focus:outline-none focus:ring-1 focus:ring-primary"
                  />
                </label>
              </div>
            </div>

            {/* Destination Inputs */}
            <div className="p-space-xs rounded-xl bg-surface-container-low/90 flex flex-col gap-1.5">
              <div className="flex items-center gap-1.5 text-secondary font-badge-label text-badge-label uppercase">
                <MapPin className="w-3.5 h-3.5" />
                <span>Destination</span>
              </div>
              <input
                type="text"
                value={destLabel}
                onChange={(e) => setDestLabel(e.target.value)}
                placeholder="Destination label (optional)"
                aria-label="Destination Label"
                className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-body-sm text-body-sm focus:outline-none focus:ring-1 focus:ring-secondary"
              />
              <div className="grid grid-cols-2 gap-2">
                <label className="flex flex-col gap-0.5">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Latitude
                  </span>
                  <input
                    type="number"
                    step="0.0001"
                    value={destLat}
                    onChange={(e) => setDestLat(e.target.value)}
                    aria-label="Destination Latitude"
                    className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-telemetry-sm text-telemetry-sm focus:outline-none focus:ring-1 focus:ring-secondary"
                  />
                </label>
                <label className="flex flex-col gap-0.5">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Longitude
                  </span>
                  <input
                    type="number"
                    step="0.0001"
                    value={destLng}
                    onChange={(e) => setDestLng(e.target.value)}
                    aria-label="Destination Longitude"
                    className="w-full px-2 py-1 rounded bg-surface-container-lowest text-on-surface font-telemetry-sm text-telemetry-sm focus:outline-none focus:ring-1 focus:ring-secondary"
                  />
                </label>
              </div>
            </div>
          </div>

          {/* Route Comparison Cards */}
          <div className="flex items-center justify-between">
            <h2 className="font-headline-md text-headline-md text-on-surface flex items-center gap-2">
              <RouteIcon className="w-4 h-4 text-primary" />
              <span>Route Comparison</span>
            </h2>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              {routes.length} {routes.length === 1 ? 'Route' : 'Routes'}
            </span>
          </div>

          {routes.length === 0 && !loading && (
            <div className="p-space-md rounded-2xl bg-surface-container-high/60 text-on-surface-variant font-body-sm text-body-sm">
              Set origin and destination coordinates and click &ldquo;Plan Smart Route&rdquo; to
              compare OSRM alternatives.
            </div>
          )}

          <div className="flex flex-col gap-space-sm">
            {routes.map((route) => {
              const isSelected = route.route_id === selectedRouteId;
              const routeIsDemo = Boolean(route.is_demo_congestion || isDemoCongestion);
              return (
                <div
                  key={route.route_id}
                  onClick={() => setSelectedRouteId(route.route_id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      setSelectedRouteId(route.route_id);
                    }
                  }}
                  className={`relative overflow-hidden p-space-md rounded-2xl backdrop-blur-xl flex flex-col gap-space-sm transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-surface-container-high/95 ring-2 ring-primary shadow-[0_0_24px_rgba(76,215,245,0.2)]'
                      : 'bg-surface-container-high/60 hover:bg-surface-container-high/80 shadow-md'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-telemetry-md text-telemetry-md font-bold text-on-surface">
                        {route.route_id}
                      </span>
                      {route.is_recommended && (
                        <span className="flex items-center gap-1 px-2 py-0.5 rounded bg-secondary text-on-secondary font-badge-label text-badge-label uppercase">
                          <CheckCircle2 className="w-3 h-3" />
                          Recommended
                        </span>
                      )}
                      {routeIsDemo && (
                        <span className="px-2 py-0.5 rounded bg-tertiary-container text-on-tertiary-container font-badge-label text-badge-label uppercase">
                          DEMO
                        </span>
                      )}
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded font-badge-label text-badge-label uppercase ${getCongestionBadgeClasses(
                        route.congestion_level
                      )}`}
                    >
                      {route.congestion_level}
                    </span>
                  </div>

                  {route.name && (
                    <p className="font-title-sm text-title-sm text-on-surface-variant">
                      {route.name}
                    </p>
                  )}

                  <div className="grid grid-cols-3 gap-2 p-space-xs bg-surface-container-low/80 rounded-xl">
                    <div className="flex flex-col">
                      <span className="font-badge-label text-badge-label text-on-surface-variant uppercase">
                        Distance
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-on-surface font-bold">
                        {Number(route.distance_km).toFixed(2)} km
                      </span>
                    </div>
                    <div className="flex flex-col">
                      <span className="font-badge-label text-badge-label text-on-surface-variant uppercase">
                        Est. Duration
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-primary font-bold">
                        {Number(route.estimated_duration_minutes).toFixed(1)} min
                      </span>
                    </div>
                    <div className="flex flex-col">
                      <span className="font-badge-label text-badge-label text-on-surface-variant uppercase">
                        Congested Segs
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-on-surface font-bold">
                        {route.congested_segments_count ?? 0}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-start gap-1.5 font-body-sm text-body-sm text-on-surface-variant">
                    <Info className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                    <span>{route.recommendation_reason}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
