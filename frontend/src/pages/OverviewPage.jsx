import React, { useState, useEffect } from 'react';
import {
  Car,
  TrendingUp,
  AlertTriangle,
  ShieldCheck,
  Map as MapIcon,
  Layers,
  Video,
  Flame,
  SlidersHorizontal,
  Navigation,
  Maximize2,
  CheckCircle2,
  Cpu,
  History,
  Megaphone,
  Siren,
  X,
  Check,
  XCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  PieChart,
  Pie,
} from 'recharts';
import {
  OVERVIEW_PRESETS,
  CONGESTION_HOTSPOTS,
  HOURLY_VOLUME_TREND,
  CONGESTION_SPLIT_DATA,
  OVERVIEW_INCIDENTS,
  OVERVIEW_EDGE_TELEMETRY,
  OVERVIEW_CAMERA_PREVIEW,
} from '../data/mockTrafficData';

export default function OverviewPage() {
  const [activePreset, setActivePreset] = useState('LIVE REALTIME');
  const [liveVehicleCount, setLiveVehicleCount] = useState(
    OVERVIEW_PRESETS['LIVE REALTIME'].vehiclesDetected
  );
  const [activeLayer, setActiveLayer] = useState('congestion');
  const [showIncidentMarkers, setShowIncidentMarkers] = useState(true);
  const [mapZoom, setMapZoom] = useState(1);
  const [selectedHotspot, setSelectedHotspot] = useState(null);
  const [incidents, setIncidents] = useState(OVERVIEW_INCIDENTS);
  const [reviewIncident, setReviewIncident] = useState(null);
  const [toastMessage, setToastMessage] = useState(null);
  const [edgeTelemetry, setEdgeTelemetry] = useState(OVERVIEW_EDGE_TELEMETRY);

  const preset = OVERVIEW_PRESETS[activePreset];

  // Live micro-telemetry jitter (vehicle counter + edge latency)
  useEffect(() => {
    const interval = setInterval(() => {
      if (activePreset === 'LIVE REALTIME') {
        setLiveVehicleCount((prev) => prev + Math.floor(Math.random() * 7) + 1);
      }
      setEdgeTelemetry([
        { label: 'YOLOv8 Inference', value: `${17 + Math.floor(Math.random() * 3)} ms`, tone: 'primary' },
        { label: 'ByteTrack ID Persist', value: '99.4%', tone: 'secondary' },
        { label: 'WebSocket Latency', value: `${22 + Math.floor(Math.random() * 5)} ms`, tone: 'tertiary' },
      ]);
    }, 4500);
    return () => clearInterval(interval);
  }, [activePreset]);

  const showToast = (msg) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  const handlePresetClick = (key) => {
    setActivePreset(key);
    setLiveVehicleCount(OVERVIEW_PRESETS[key].vehiclesDetected);
    if (key === 'HEATMAP') {
      setActiveLayer('heatmap');
    } else if (activeLayer === 'heatmap') {
      setActiveLayer('congestion');
    }
  };

  const handleVerifyIncident = (id) => {
    setIncidents((prev) =>
      prev.map((inc) =>
        inc.id === id
          ? {
              ...inc,
              status: 'VERIFIED INCIDENT',
              severity: 'moderate',
              dispatchNote: '108/112 CAD Unit Dispatched',
            }
          : inc
      )
    );
    setReviewIncident(null);
    showToast(`Incident #${id} verified & routed to 108/112 CAD Dispatch.`);
  };

  const handleDismissIncident = (id) => {
    setIncidents((prev) =>
      prev.map((inc) =>
        inc.id === id
          ? {
              ...inc,
              status: 'RESOLVED',
              severity: 'resolved',
              dispatchNote: 'Marked False Positive by Operator',
            }
          : inc
      )
    );
    setReviewIncident(null);
    showToast(`Incident #${id} dismissed and logged as resolved.`);
  };

  const candidateIncidents = incidents.filter((i) => i.status === 'CANDIDATE');
  const activeIncidentCount = incidents.filter((i) => i.status !== 'RESOLVED').length;

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 px-4 py-3 rounded-xl bg-surface-container-highest/95 backdrop-blur-xl border border-primary/40 shadow-2xl flex items-center gap-2 font-telemetry-sm text-telemetry-sm text-on-surface">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Dynamic Demo Simulation Notice Banner */}
      <div className="relative overflow-hidden rounded-xl bg-surface-container-high/90 backdrop-blur-xl p-space-sm mb-space-md shadow-lg">
        <div className="absolute -right-12 -top-12 w-48 h-48 bg-primary/10 rounded-full blur-3xl pointer-events-none" />
        <div className="flex flex-wrap items-center justify-between gap-space-sm relative z-10">
          <div className="flex items-center gap-space-sm">
            <span className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-tertiary opacity-80" />
              <span className="relative inline-flex rounded-full h-3 w-3 bg-tertiary" />
            </span>
            <div className="flex flex-wrap items-center gap-x-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm uppercase tracking-wider text-tertiary font-bold">
                DEMO SIMULATION ACTIVE
              </span>
              <span className="text-on-surface-variant font-body-sm text-body-sm">
                — All metrics, feeds &amp; incident candidate alerts are synthetic mock data for pilot presentation
              </span>
            </div>
          </div>
          <div className="flex items-center gap-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm bg-surface-container text-secondary px-space-sm py-0.5 rounded-full">
              STATE OPS HUB #07
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              SEED: BBS-SYNTH-92
            </span>
          </div>
        </div>
      </div>

      {/* Operational Header Block */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-space-md mb-space-lg">
        <div>
          <div className="flex items-center gap-space-xs mb-1">
            <span className="font-badge-label text-badge-label uppercase text-primary tracking-widest">
              STATE-WIDE TRAFFIC SURVEILLANCE &amp; CAD SYSTEM
            </span>
            <span className="text-on-surface-variant text-body-sm">•</span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              PILOT: BHUBANESWAR URBAN ZONE
            </span>
          </div>
          <h1 className="font-headline-xl text-headline-xl text-on-surface font-bold tracking-tight">
            Intelligent Traffic Overview
          </h1>
          <p className="font-body-md text-body-md text-on-surface-variant mt-0.5">
            Real-time road intelligence and emergency monitoring telemetry • Synchronized via Integrated Command Center (ICMC)
          </p>
        </div>

        {/* Quick Action / Preset Filter Controls */}
        <div className="flex flex-wrap items-center gap-space-xs bg-surface-container-low p-1.5 rounded-xl shadow-inner">
          {Object.keys(OVERVIEW_PRESETS).map((key) => {
            const isActive = activePreset === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => handlePresetClick(key)}
                className={`px-space-sm py-1 rounded-lg font-telemetry-sm text-telemetry-sm transition-all ${
                  isActive
                    ? 'bg-primary-container text-on-primary-container font-semibold shadow-sm'
                    : 'text-on-surface-variant hover:text-on-surface'
                }`}
              >
                {key}
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => showToast('Telemetry polling interval synced at 500ms (ICMC Node 01).')}
            className="p-1.5 rounded-lg bg-surface-container-high text-primary hover:bg-surface-bright transition-all"
            title="Broadcast Config"
          >
            <SlidersHorizontal className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Row 1: Four Liquid Frosted Glass KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-gutter-desktop mb-space-lg">
        {/* KPI 1: Total Vehicles Detected */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl transition-all hover:bg-surface-container/90 group">
          <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent via-primary to-transparent opacity-80" />
          <div className="flex items-center justify-between mb-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant tracking-wider">
              VEHICLES DETECTED (24H)
            </span>
            <Car className="w-4 h-4 text-primary" />
          </div>
          <div className="flex items-baseline justify-between mb-space-xs">
            <span className="font-telemetry-lg text-telemetry-lg text-on-surface tracking-tight">
              {liveVehicleCount.toLocaleString()}
            </span>
            <span className="inline-flex items-center gap-0.5 font-telemetry-sm text-telemetry-sm text-secondary bg-surface-container-high px-space-xs py-0.5 rounded">
              <TrendingUp className="w-3 h-3" /> {preset.vehiclesDelta}
            </span>
          </div>
          {/* Mini Sparkline SVG */}
          <div className="w-full h-8 mb-space-sm">
            <svg className="w-full h-full text-primary" fill="none" preserveAspectRatio="none" viewBox="0 0 160 30">
              <path
                d="M0,24 Q20,18 40,22 T80,12 T120,15 T160,4"
                fill="none"
                stroke="currentColor"
                strokeLinecap="round"
                strokeWidth="2"
              />
              <path
                d="M0,24 Q20,18 40,22 T80,12 T120,15 T160,4 L160,30 L0,30 Z"
                fill="currentColor"
                fillOpacity="0.12"
              />
            </svg>
          </div>
          {/* Segment breakdown */}
          <div className="grid grid-cols-3 gap-1 pt-1 bg-surface-container-lowest/40 rounded-lg p-1 text-center font-telemetry-sm text-telemetry-sm">
            <div>
              <span className="text-on-surface-variant block text-[10px]">Cars</span>
              <span className="text-primary font-bold">{preset.vehicleSplit.cars}%</span>
            </div>
            <div>
              <span className="text-on-surface-variant block text-[10px]">2-Wheelers</span>
              <span className="text-secondary font-bold">{preset.vehicleSplit.twoWheelers}%</span>
            </div>
            <div>
              <span className="text-on-surface-variant block text-[10px]">Bus/Heavy</span>
              <span className="text-tertiary font-bold">{preset.vehicleSplit.heavy}%</span>
            </div>
          </div>
        </div>

        {/* KPI 2: Active Congestion Hotspots */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl transition-all hover:bg-surface-container/90">
          <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent via-tertiary to-transparent opacity-80" />
          <div className="flex items-center justify-between mb-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant tracking-wider">
              CONGESTION HOTSPOTS
            </span>
            <AlertTriangle className="w-4 h-4 text-tertiary" />
          </div>
          <div className="flex items-baseline justify-between mb-space-xs">
            <span className="font-telemetry-lg text-telemetry-lg text-tertiary tracking-tight">
              {preset.hotspotsCount}
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-tertiary bg-surface-container-high px-space-xs py-0.5 rounded">
              {preset.hotspotsBreakdown}
            </span>
          </div>
          {/* Hotspots status pills */}
          <div className="flex flex-wrap gap-1 mt-space-sm h-14 overflow-y-auto pr-0.5">
            {CONGESTION_HOTSPOTS.map((spot) => {
              const isSelected = selectedHotspot === spot.id;
              const chipStyle =
                spot.severity === 'severe'
                  ? 'bg-error-container text-error font-medium'
                  : spot.severity === 'moderate'
                  ? 'bg-surface-container-highest text-tertiary font-medium'
                  : 'bg-surface-container-highest text-on-surface-variant';
              const dotColor =
                spot.severity === 'severe'
                  ? 'bg-error'
                  : spot.severity === 'moderate'
                  ? 'bg-tertiary'
                  : 'bg-secondary';
              return (
                <button
                  key={spot.id}
                  type="button"
                  onClick={() => setSelectedHotspot(isSelected ? null : spot.id)}
                  className={`inline-flex items-center gap-1 font-badge-label text-badge-label px-2 py-0.5 rounded-full transition-all ${chipStyle} ${
                    isSelected ? 'ring-1 ring-primary' : ''
                  }`}
                >
                  {spot.severity !== 'normal' && (
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${dotColor} ${
                        spot.pulsing ? 'animate-pulse' : ''
                      }`}
                    />
                  )}
                  {spot.name}
                </button>
              );
            })}
          </div>
        </div>

        {/* KPI 3: Pending Accident Alerts (Pulsing Red Glass) */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl transition-all hover:bg-surface-container/90">
          <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent via-error to-transparent opacity-100" />
          <div className="flex items-center justify-between mb-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm uppercase text-error tracking-wider font-bold">
              ACCIDENT CANDIDATES
            </span>
            <span className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-error opacity-75" />
              <span className="relative inline-flex rounded-full h-3 w-3 bg-error" />
            </span>
          </div>
          <div className="flex items-baseline justify-between mb-space-xs">
            <span className="font-telemetry-lg text-telemetry-lg text-error tracking-tight">
              {candidateIncidents.length > 0
                ? `${candidateIncidents.length + 1} Candidates`
                : '0 Candidates'}
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-error bg-error-container/60 px-space-xs py-0.5 rounded uppercase">
              {candidateIncidents.length > 0 ? 'Urgent' : 'Clear'}
            </span>
          </div>
          {/* Action status box */}
          <div className="mt-space-sm p-space-xs bg-error-container/20 rounded-lg flex items-center justify-between">
            <div className="flex items-center gap-space-xs min-w-0">
              <Siren className="w-5 h-5 text-error animate-pulse shrink-0" />
              <div className="flex flex-col min-w-0">
                <span className="font-title-sm text-title-sm text-on-surface leading-tight truncate">
                  {candidateIncidents[0] ? 'Awaiting Verification' : 'All Candidates Triaged'}
                </span>
                <span className="font-telemetry-sm text-telemetry-sm text-error truncate">
                  {candidateIncidents[0]
                    ? `Khandagiri • ${candidateIncidents[0].confidence}% Conf`
                    : 'Queue Synchronized'}
                </span>
              </div>
            </div>
            {candidateIncidents[0] && (
              <button
                type="button"
                onClick={() => setReviewIncident(candidateIncidents[0])}
                className="bg-primary text-on-primary font-telemetry-sm text-telemetry-sm px-space-sm py-1 rounded font-bold hover:brightness-110 active:scale-95 transition-all shadow-sm shrink-0"
              >
                REVIEW
              </button>
            )}
          </div>
        </div>

        {/* KPI 4: Verified Incidents & SLA */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl transition-all hover:bg-surface-container/90">
          <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent via-secondary to-transparent opacity-80" />
          <div className="flex items-center justify-between mb-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant tracking-wider">
              VERIFIED INCIDENTS (TODAY)
            </span>
            <ShieldCheck className="w-4 h-4 text-secondary" />
          </div>
          <div className="flex items-baseline justify-between mb-space-xs">
            <span className="font-telemetry-lg text-telemetry-lg text-secondary tracking-tight">
              {preset.verifiedToday} Today
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary bg-surface-container-high px-space-xs py-0.5 rounded">
              {preset.resolvedToday} Resolved
            </span>
          </div>
          {/* Metrics bar */}
          <div className="mt-space-sm space-y-1">
            <div className="flex justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <span>Avg Dispatch SLA</span>
              <span className="text-on-surface font-bold">{preset.avgDispatchSla}</span>
            </div>
            <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-secondary h-full rounded-full transition-all duration-500"
                style={{ width: `${preset.slaProgress}%` }}
              />
            </div>
            <div className="flex justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant pt-0.5">
              <span>Emergency 108/112 CAD</span>
              <span className="text-secondary font-mono">100% Synced</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Split Architecture: 2/3 Map Canvas + 1/3 Right Rail Telemetry */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-desktop items-start">
        {/* LEFT & CENTER (8 of 12 columns): Interactive Geospatial HUD + 24H Volume Graph */}
        <div className="lg:col-span-8 flex flex-col gap-space-lg">
          {/* Geospatial Tactical HUD Card */}
          <div className="relative rounded-2xl bg-surface-container-low/90 backdrop-blur-2xl p-space-md shadow-2xl overflow-hidden min-h-[560px] flex flex-col justify-between">
            {/* HUD Header Controls Overlay */}
            <div className="relative z-20 flex flex-wrap items-center justify-between gap-space-sm bg-surface-container-lowest/80 backdrop-blur-md p-space-sm rounded-xl shadow-md">
              <div className="flex items-center gap-space-sm">
                <MapIcon className="w-5 h-5 text-primary shrink-0" />
                <div>
                  <div className="flex items-center gap-space-xs">
                    <span className="font-headline-md text-headline-md text-on-surface font-bold">
                      Bhubaneswar Live Arterial Vector Canvas
                    </span>
                    <span className="h-2 w-2 rounded-full bg-secondary animate-ping" />
                  </div>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    GEOJSON SYNTHESIS • COORD REF: 20.2961° N, 85.8245° E • AUTO-POLL 500MS
                  </span>
                </div>
              </div>

              {/* Layer Switches */}
              <div className="flex flex-wrap items-center gap-1 bg-surface-container p-1 rounded-lg">
                <button
                  type="button"
                  onClick={() => setActiveLayer('congestion')}
                  className={`px-space-sm py-1 rounded font-telemetry-sm text-telemetry-sm flex items-center gap-1 transition-colors ${
                    activeLayer === 'congestion'
                      ? 'bg-primary-container text-on-primary-container font-semibold'
                      : 'text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" /> Congestion
                </button>
                <button
                  type="button"
                  onClick={() => setActiveLayer('cctv')}
                  className={`px-space-sm py-1 rounded font-telemetry-sm text-telemetry-sm flex items-center gap-1 transition-colors ${
                    activeLayer === 'cctv'
                      ? 'bg-primary-container text-on-primary-container font-semibold'
                      : 'text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  <Video className="w-3.5 h-3.5" /> CCTV
                </button>
                <button
                  type="button"
                  onClick={() => setActiveLayer('heatmap')}
                  className={`px-space-sm py-1 rounded font-telemetry-sm text-telemetry-sm flex items-center gap-1 transition-colors ${
                    activeLayer === 'heatmap'
                      ? 'bg-primary-container text-on-primary-container font-semibold'
                      : 'text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  <Flame className="w-3.5 h-3.5" /> Heatmap
                </button>
                <button
                  type="button"
                  onClick={() => setShowIncidentMarkers((v) => !v)}
                  className={`px-space-sm py-1 rounded font-telemetry-sm text-telemetry-sm flex items-center gap-1 font-bold transition-colors ${
                    showIncidentMarkers
                      ? 'text-error bg-error-container/40'
                      : 'text-on-surface-variant bg-surface-container-high/40'
                  }`}
                >
                  <AlertTriangle className="w-3.5 h-3.5" /> Incident Markers ({activeIncidentCount})
                </button>
              </div>
            </div>

            {/* Tactical Canvas Simulation Area */}
            <div className="relative w-full h-[380px] my-space-md rounded-xl overflow-hidden bg-surface-container-lowest flex items-center justify-center shadow-inner group">
              {/* Background Synthetic Grid Lines */}
              <div className="absolute inset-0 bg-[radial-gradient(#12b8d5_1px,transparent_1px)] [background-size:24px_24px] opacity-15" />

              {/* Zoomable Vector Layer */}
              <div
                className="relative w-full h-full transition-transform duration-300"
                style={{ transform: `scale(${mapZoom})` }}
              >
                <svg className="absolute inset-0 w-full h-full" preserveAspectRatio="none" viewBox="0 0 900 450">
                  <defs>
                    <filter height="140%" id="glowGreen" width="140%" x="-20%" y="-20%">
                      <feDropShadow dx="0" dy="0" floodColor="#4fdbc8" floodOpacity="0.7" stdDeviation="4" />
                    </filter>
                    <filter height="140%" id="glowAmber" width="140%" x="-20%" y="-20%">
                      <feDropShadow dx="0" dy="0" floodColor="#ffb955" floodOpacity="0.8" stdDeviation="4" />
                    </filter>
                    <filter height="140%" id="glowRed" width="140%" x="-20%" y="-20%">
                      <feDropShadow dx="0" dy="0" floodColor="#ffb4ab" floodOpacity="0.9" stdDeviation="6" />
                    </filter>
                    <radialGradient id="thermalHotspot" cx="50%" cy="50%" r="50%">
                      <stop offset="0%" stopColor="#ffb4ab" stopOpacity="0.55" />
                      <stop offset="50%" stopColor="#ffb955" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#091422" stopOpacity="0" />
                    </radialGradient>
                  </defs>

                  {/* Secondary roads grid */}
                  <path
                    d="M50,100 L850,90 M80,240 L820,245 M60,350 L840,360 M140,40 L160,420 M320,30 L340,410 M520,40 L510,430 M720,30 L730,420"
                    opacity="0.4"
                    stroke="#2b3545"
                    strokeDasharray="3,3"
                    strokeWidth="2"
                  />

                  {/* Heatmap Thermal Blobs when Heatmap layer is active */}
                  {activeLayer === 'heatmap' && (
                    <>
                      <circle cx="220" cy="220" r="90" fill="url(#thermalHotspot)" />
                      <circle cx="650" cy="155" r="110" fill="url(#thermalHotspot)" />
                      <circle cx="430" cy="240" r="70" fill="url(#thermalHotspot)" />
                    </>
                  )}

                  {/* Janpath Boulevard: FREE FLOW */}
                  <path
                    d="M 120,410 C 260,320 400,220 540,140 C 660,70 780,40 860,35"
                    fill="none"
                    filter="url(#glowGreen)"
                    stroke="#4fdbc8"
                    strokeLinecap="round"
                    strokeWidth="7"
                  />
                  <path
                    className="animate-pulse"
                    d="M 120,410 C 260,320 400,220 540,140 C 660,70 780,40 860,35"
                    fill="none"
                    stroke="#d8e3f7"
                    strokeDasharray="8,8"
                    strokeLinecap="round"
                    strokeWidth="1.5"
                  />

                  {/* Cuttack-Puri Bypass: MODERATE */}
                  <path
                    d="M 60,70 Q 220,180 430,220 T 780,390"
                    fill="none"
                    filter="url(#glowAmber)"
                    stroke="#ffb955"
                    strokeLinecap="round"
                    strokeWidth="6"
                  />

                  {/* Khandagiri Connector: DENSE */}
                  <path
                    d="M 180,260 L 310,210"
                    fill="none"
                    filter="url(#glowRed)"
                    stroke="#ffb4ab"
                    strokeLinecap="round"
                    strokeWidth="8"
                  />

                  {/* Rasulgarh Flyover Hub: SEVERE */}
                  <path
                    className="animate-pulse"
                    d="M 620,180 L 710,135"
                    fill="none"
                    filter="url(#glowRed)"
                    stroke="#ffb4ab"
                    strokeLinecap="round"
                    strokeWidth="9"
                  />

                  {/* Radar / CCTV Coverage Cones */}
                  <polygon
                    fill="#4cd7f5"
                    opacity={activeLayer === 'cctv' ? '0.32' : '0.12'}
                    points="400,220 440,170 360,170"
                  />
                  <polygon
                    fill="#ffb4ab"
                    opacity={activeLayer === 'cctv' ? '0.32' : '0.15'}
                    points="650,150 710,100 660,80"
                  />
                  {activeLayer === 'cctv' && (
                    <>
                      <circle cx="216" cy="216" r="7" fill="#4cd7f5" />
                      <circle cx="400" cy="220" r="7" fill="#4cd7f5" />
                      <circle cx="650" cy="150" r="7" fill="#4fdbc8" />
                    </>
                  )}
                </svg>

                {/* Interactive Node 1: Khandagiri Candidate Incident */}
                {showIncidentMarkers && (
                  <button
                    type="button"
                    onClick={() => {
                      if (candidateIncidents[0]) setReviewIncident(candidateIncidents[0]);
                    }}
                    className="absolute left-[24%] top-[48%] -translate-x-1/2 -translate-y-1/2 z-30 flex flex-col items-center cursor-pointer group/pin"
                  >
                    <span className="relative flex h-8 w-8 items-center justify-center">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-error opacity-80" />
                      <span className="relative inline-flex rounded-full h-5 w-5 bg-error items-center justify-center shadow-lg">
                        <AlertTriangle className="w-3 h-3 text-on-error" />
                      </span>
                    </span>
                    <div className="mt-1 px-2 py-1 rounded bg-surface-container-highest/95 backdrop-blur-md shadow-xl text-center transform transition-all group-hover/pin:scale-105">
                      <span className="font-telemetry-sm text-telemetry-sm text-error font-bold block leading-none">
                        INCIDENT CANDIDATE #ORI-8821
                      </span>
                      <span className="font-body-sm text-body-sm text-on-surface text-[10px]">
                        Khandagiri Flyover Approach • 91% Conf
                      </span>
                    </div>
                  </button>
                )}

                {/* Interactive Node 2: Rasulgarh Intersection */}
                <div
                  className={`absolute left-[72%] top-[34%] -translate-x-1/2 -translate-y-1/2 z-30 flex flex-col items-center cursor-pointer transition-transform ${
                    selectedHotspot === 'rasulgarh' ? 'scale-125' : ''
                  }`}
                  onClick={() => setSelectedHotspot('rasulgarh')}
                >
                  <div className="h-4 w-4 rounded-full bg-tertiary flex items-center justify-center animate-bounce shadow-md">
                    <span className="h-2 w-2 rounded-full bg-surface-container-lowest" />
                  </div>
                  <div className="mt-1 px-2 py-0.5 rounded bg-surface-container-high/90 backdrop-blur-md shadow text-center">
                    <span className="font-telemetry-sm text-telemetry-sm text-tertiary font-bold leading-none block">
                      Rasulgarh Sq
                    </span>
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant text-[9px]">
                      Speed: 8 km/h
                    </span>
                  </div>
                </div>

                {/* Interactive Node 3: Master Canteen / Janpath */}
                <div className="absolute left-[44%] top-[56%] -translate-x-1/2 -translate-y-1/2 z-30 flex flex-col items-center">
                  <div className="h-3 w-3 rounded-full bg-secondary shadow-md" />
                  <div className="mt-1 px-1.5 py-0.5 rounded bg-surface-container-high/70 backdrop-blur-md">
                    <span className="font-telemetry-sm text-telemetry-sm text-secondary text-[10px]">
                      Janpath: 42 km/h
                    </span>
                  </div>
                </div>
              </div>

              {/* Floating Map Compass & Zoom Mini Controls */}
              <div className="absolute right-space-sm bottom-space-sm z-20 flex flex-col gap-1 bg-surface-container-high/80 backdrop-blur-md p-1 rounded-lg shadow-md">
                <button
                  type="button"
                  onClick={() => setMapZoom((z) => Math.min(1.4, +(z + 0.1).toFixed(1)))}
                  className="w-7 h-7 flex items-center justify-center rounded bg-surface-container hover:bg-surface-bright text-on-surface transition-colors font-bold"
                  title="Zoom In"
                >
                  +
                </button>
                <button
                  type="button"
                  onClick={() => setMapZoom((z) => Math.max(0.8, +(z - 0.1).toFixed(1)))}
                  className="w-7 h-7 flex items-center justify-center rounded bg-surface-container hover:bg-surface-bright text-on-surface transition-colors font-bold"
                  title="Zoom Out"
                >
                  -
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMapZoom(1);
                    setSelectedHotspot(null);
                  }}
                  className="w-7 h-7 flex items-center justify-center rounded bg-surface-container hover:bg-surface-bright text-primary transition-colors"
                  title="Reset Canvas"
                >
                  <Navigation className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Live Corridors Legend Floating Pill */}
              <div className="absolute left-space-sm bottom-space-sm z-20 flex items-center gap-space-sm bg-surface-container-high/90 backdrop-blur-md px-space-sm py-1.5 rounded-lg shadow-lg">
                <div className="flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm">
                  <span className="h-2 w-4 rounded-full bg-secondary inline-block" />
                  <span className="text-on-surface-variant">&gt;35 km/h</span>
                </div>
                <div className="flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm">
                  <span className="h-2 w-4 rounded-full bg-tertiary inline-block" />
                  <span className="text-on-surface-variant">15-35 km/h</span>
                </div>
                <div className="flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm">
                  <span className="h-2 w-4 rounded-full bg-error inline-block" />
                  <span className="text-on-surface-variant">&lt;15 km/h</span>
                </div>
              </div>
            </div>

            {/* Vector Canvas Footnote Status Strip */}
            <div className="relative z-20 flex flex-wrap items-center justify-between text-on-surface-variant font-telemetry-sm text-telemetry-sm pt-space-xs">
              <div className="flex items-center gap-space-sm">
                <span className="flex items-center gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
                  AI Computer-Vision Node: ACTIVE
                </span>
                <span>•</span>
                <span>Edge Synced: 0.14s ago</span>
              </div>
              <button
                type="button"
                onClick={() => showToast('High-Res GeoJSON layer synchronized for Bhubaneswar Smart Pilot.')}
                className="flex items-center gap-space-xs text-primary cursor-pointer hover:underline"
              >
                <Maximize2 className="w-3.5 h-3.5" />
                <span>Open High-Res Geographic Canvas</span>
              </button>
            </div>
          </div>

          {/* Traffic Volume Trend (24-Hour Comparative Histogram using Recharts) */}
          <div className="relative rounded-2xl bg-surface-container-low/90 backdrop-blur-xl p-space-md shadow-xl overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-space-sm mb-space-md">
              <div>
                <div className="flex items-center gap-space-xs">
                  <span className="font-headline-md text-headline-md text-on-surface font-bold">
                    24-Hour Traffic Volume Trend
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary bg-surface-container px-space-xs py-0.5 rounded">
                    VEHICLE/HR
                  </span>
                </div>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  Comparing Today&apos;s Sensor Stream against Historical Baseline (30-day Avg)
                </p>
              </div>
              <div className="flex items-center gap-space-md font-telemetry-sm text-telemetry-sm">
                <div className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded bg-primary" />
                  <span className="text-on-surface">Today (Active)</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded bg-surface-container-highest" />
                  <span className="text-on-surface-variant">Baseline Norm</span>
                </div>
              </div>
            </div>

            <div className="w-full h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={HOURLY_VOLUME_TREND} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2b3545" opacity={0.45} vertical={false} />
                  <XAxis
                    dataKey="hour"
                    tick={{ fill: '#869397', fontSize: 10, fontFamily: 'JetBrains Mono' }}
                    axisLine={false}
                    tickLine={false}
                    interval={2}
                  />
                  <YAxis
                    tick={{ fill: '#869397', fontSize: 10, fontFamily: 'JetBrains Mono' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#16202f',
                      border: '1px solid #3d494c',
                      borderRadius: '0.5rem',
                      fontSize: '12px',
                      color: '#d8e3f7',
                    }}
                  />
                  <Bar dataKey="baseline" name="Baseline Norm" fill="#2b3545" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="today" name="Today (Active)" radius={[3, 3, 0, 0]}>
                    {HOURLY_VOLUME_TREND.map((entry, idx) => (
                      <Cell
                        key={`cell-${idx}`}
                        fill={
                          entry.isSurge
                            ? '#ffb955'
                            : entry.isActive || entry.isCurrent || entry.isPeak
                            ? '#4cd7f5'
                            : '#12b8d5'
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="flex justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant px-2 pt-2">
              <span>00:00</span>
              <span>04:00</span>
              <span>08:00 (AM Peak)</span>
              <span>12:00</span>
              <span className="text-primary font-bold">{preset.currentHourLabel}</span>
              <span>18:00 (PM Peak)</span>
              <span>22:00</span>
            </div>
          </div>
        </div>

        {/* RIGHT RAIL (4 of 12 columns): Emergency Feeds, Donut Distribution, Node Health & AI Telemetry */}
        <div className="lg:col-span-4 flex flex-col gap-space-lg">
          {/* Module 1: Recent Emergency & AI Alerts Feed */}
          <div className="relative rounded-2xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl">
            <div className="flex items-center justify-between mb-space-sm">
              <div className="flex items-center gap-space-xs">
                <Siren className="w-5 h-5 text-error" />
                <span className="font-headline-md text-headline-md text-on-surface font-bold">
                  Live AI Incident Stream
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm bg-error-container text-on-error-container px-space-xs py-0.5 rounded font-bold">
                {activeIncidentCount} ACTIVE
              </span>
            </div>

            <div className="flex flex-col gap-space-sm">
              {incidents.map((inc) => {
                if (inc.status === 'CANDIDATE') {
                  return (
                    <div
                      key={inc.id}
                      className="p-space-sm rounded-xl bg-error-container/30 backdrop-blur-md transition-all hover:bg-error-container/40"
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-telemetry-sm text-telemetry-sm font-bold text-error flex items-center gap-1">
                          <span className="h-2 w-2 rounded-full bg-error animate-ping" />
                          #{inc.id} • {inc.status}
                        </span>
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          {inc.timeAgo}
                        </span>
                      </div>
                      <span className="font-title-sm text-title-sm text-on-surface block font-semibold">
                        {inc.location}
                      </span>
                      <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                        {inc.description}
                      </p>
                      <div className="mt-space-sm flex items-center justify-between pt-1">
                        <span className="font-telemetry-sm text-telemetry-sm text-error bg-surface-container-highest px-2 py-0.5 rounded">
                          SLA: {inc.slaRemaining}
                        </span>
                        <button
                          type="button"
                          onClick={() => setReviewIncident(inc)}
                          className="bg-primary text-on-primary font-telemetry-sm text-telemetry-sm px-space-sm py-1 rounded font-bold hover:brightness-110 active:scale-95 transition-all"
                        >
                          Review &amp; Confirm
                        </button>
                      </div>
                    </div>
                  );
                }

                if (inc.status === 'RESOLVED') {
                  return (
                    <div
                      key={inc.id}
                      className="p-space-sm rounded-xl bg-surface-container/60 backdrop-blur-md opacity-80 transition-all hover:opacity-100"
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-telemetry-sm text-telemetry-sm font-bold text-secondary flex items-center gap-1">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          #{inc.id} • {inc.status}
                        </span>
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          {inc.timeAgo}
                        </span>
                      </div>
                      <span className="font-title-sm text-title-sm text-on-surface block font-semibold">
                        {inc.location}
                      </span>
                      <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                        {inc.description}
                      </p>
                    </div>
                  );
                }

                return (
                  <div
                    key={inc.id}
                    className="p-space-sm rounded-xl bg-surface-container-high/80 backdrop-blur-md transition-all hover:bg-surface-container-high"
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-telemetry-sm text-telemetry-sm font-bold text-tertiary flex items-center gap-1">
                        <span className="h-2 w-2 rounded-full bg-tertiary" />
                        #{inc.id} • {inc.status}
                      </span>
                      <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                        {inc.timeAgo}
                      </span>
                    </div>
                    <span className="font-title-sm text-title-sm text-on-surface block font-semibold">
                      {inc.location}
                    </span>
                    <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                      {inc.description}
                    </p>
                    {inc.dispatchNote && (
                      <div className="mt-space-xs flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm text-secondary">
                        <CheckCircle2 className="w-3.5 h-3.5" /> {inc.dispatchNote}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Module 2: Congestion Level Distribution Donut Card (Recharts PieChart) */}
          <div className="relative rounded-2xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl">
            <div className="flex items-center justify-between mb-space-sm">
              <span className="font-headline-md text-headline-md text-on-surface font-bold">
                Network Congestion Split
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                86 SECTORS
              </span>
            </div>
            <div className="flex items-center justify-center gap-space-lg my-space-xs">
              <div className="relative w-28 h-28 flex items-center justify-center shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={CONGESTION_SPLIT_DATA}
                      dataKey="value"
                      innerRadius={34}
                      outerRadius={48}
                      startAngle={90}
                      endAngle={-270}
                      stroke="none"
                    >
                      {CONGESTION_SPLIT_DATA.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="absolute flex flex-col items-center justify-center text-center pointer-events-none">
                  <span className="font-telemetry-lg text-telemetry-lg text-on-surface font-bold leading-none">
                    62%
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant text-[10px] uppercase mt-0.5">
                    Normal
                  </span>
                </div>
              </div>

              <div className="flex flex-col gap-2 font-telemetry-sm text-telemetry-sm flex-1">
                {CONGESTION_SPLIT_DATA.map((item) => (
                  <div key={item.name} className="flex items-center justify-between gap-space-sm">
                    <div className="flex items-center gap-1.5">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: item.color }}
                      />
                      <span className="text-on-surface">{item.name}</span>
                    </div>
                    <span className="font-bold" style={{ color: item.color }}>
                      {item.value}% ({item.sectors})
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Module 3: Active Camera Network Health */}
          <div className="relative rounded-2xl bg-surface-container/70 backdrop-blur-xl p-space-md shadow-xl">
            <div className="flex items-center justify-between mb-space-xs">
              <div className="flex items-center gap-space-xs">
                <Video className="w-4 h-4 text-primary" />
                <span className="font-headline-md text-headline-md text-on-surface font-bold">
                  Camera Network Health
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary bg-surface-container px-space-xs py-0.5 rounded font-bold">
                96.8% ONLINE
              </span>
            </div>
            <div className="flex items-baseline justify-between mt-space-xs mb-space-sm">
              <div>
                <span className="font-telemetry-lg text-telemetry-lg text-on-surface">184</span>
                <span className="text-on-surface-variant font-body-sm text-body-sm"> / 190 Smart Cams</span>
              </div>
              <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm">
                <span className="text-tertiary bg-surface-container-high px-1.5 py-0.5 rounded">
                  4 Maint.
                </span>
                <span className="text-error bg-surface-container-high px-1.5 py-0.5 rounded">
                  2 Offline
                </span>
              </div>
            </div>

            <div className="relative w-full h-24 rounded-lg overflow-hidden bg-surface-container-lowest">
              <img
                className="w-full h-full object-cover opacity-70"
                alt="CAM #KG-04 Approach"
                src={OVERVIEW_CAMERA_PREVIEW.imageUrl}
              />
              <div className="absolute inset-0 bg-gradient-to-t from-surface-container-lowest via-transparent to-transparent" />
              <div className="absolute top-1.5 left-2 flex items-center gap-1 font-telemetry-sm text-telemetry-sm bg-surface-container-lowest/80 px-1.5 py-0.5 rounded text-secondary">
                <span className="h-1.5 w-1.5 rounded-full bg-secondary animate-pulse" />
                {OVERVIEW_CAMERA_PREVIEW.label}
              </div>
              <div className="absolute bottom-1.5 right-2 font-telemetry-sm text-telemetry-sm text-primary bg-surface-container-lowest/90 px-1.5 py-0.5 rounded font-mono">
                {OVERVIEW_CAMERA_PREVIEW.streamSpec}
              </div>
            </div>
          </div>

          {/* Module 4: AI Edge Telemetry & Diagnostics */}
          <div className="relative rounded-2xl bg-surface-container-high/90 backdrop-blur-xl p-space-md shadow-xl">
            <div className="flex items-center justify-between mb-space-sm">
              <div className="flex items-center gap-space-xs">
                <Cpu className="w-4 h-4 text-secondary" />
                <span className="font-headline-md text-headline-md text-on-surface font-bold">
                  Edge AI Telemetry
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase">
                TENSORRT ACCEL
              </span>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center font-telemetry-sm text-telemetry-sm">
              {edgeTelemetry.map((item) => {
                const colorClass =
                  item.tone === 'primary'
                    ? 'text-primary'
                    : item.tone === 'secondary'
                    ? 'text-secondary'
                    : 'text-tertiary';
                return (
                  <div key={item.label} className="p-2 rounded-lg bg-surface-container">
                    <span className="text-on-surface-variant block text-[10px] leading-tight mb-1">
                      {item.label}
                    </span>
                    <span className={`font-telemetry-md text-telemetry-md font-bold ${colorClass}`}>
                      {item.value}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Operational Emergency Action Dispatch Bar */}
      <div className="mt-space-lg rounded-2xl bg-surface-container/90 backdrop-blur-2xl p-space-md shadow-2xl flex flex-wrap items-center justify-between gap-space-md">
        <div className="flex items-center gap-space-md">
          <div className="h-10 w-10 rounded-xl bg-error-container flex items-center justify-center text-error shadow-inner shrink-0">
            <Siren className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-space-xs">
              <span className="font-title-sm text-title-sm text-on-surface font-bold">
                Active Protocol: Integrated Command Desk (112 / 108 CAD Link)
              </span>
              <span className="font-badge-label text-badge-label bg-secondary/20 text-secondary px-2 py-0.5 rounded-full">
                ACTIVE LINK
              </span>
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Direct automated green wave corridor readiness available for verified ambulances and emergency responders.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-space-sm">
          <button
            type="button"
            onClick={() => showToast('CAD Audit Log exported: 18 verified events today.')}
            className="px-space-md py-2 rounded-lg bg-surface-container-highest text-on-surface hover:bg-surface-bright font-telemetry-sm text-telemetry-sm transition-all flex items-center gap-1.5"
          >
            <History className="w-4 h-4" /> View Audit Logs
          </button>
          <button
            type="button"
            onClick={() => showToast('Citywide VMS & Mo Bus Corridor Advisory Broadcasted.')}
            className="px-space-md py-2 rounded-lg bg-primary-container text-on-primary-container font-telemetry-sm text-telemetry-sm font-bold shadow-md hover:brightness-110 active:scale-95 transition-all flex items-center gap-1.5"
          >
            <Megaphone className="w-4 h-4" /> Broadcast Citywide Advisory
          </button>
        </div>
      </div>

      {/* Incident Review Modal */}
      {reviewIncident && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-surface-container-lowest/80 backdrop-blur-md p-4">
          <div className="w-full max-w-lg rounded-2xl bg-surface-container p-space-lg shadow-2xl border border-outline-variant/40 flex flex-col gap-space-md">
            <div className="flex items-start justify-between">
              <div>
                <span className="font-telemetry-sm text-telemetry-sm text-error font-bold uppercase">
                  INCIDENT CANDIDATE #{reviewIncident.id}
                </span>
                <h3 className="font-headline-lg text-headline-lg text-on-surface font-bold mt-0.5">
                  {reviewIncident.location}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setReviewIncident(null)}
                className="p-1.5 rounded-lg bg-surface-container-high text-on-surface-variant hover:text-on-surface"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="relative h-44 rounded-xl overflow-hidden bg-surface-container-lowest">
              <img
                src={OVERVIEW_CAMERA_PREVIEW.imageUrl}
                alt={reviewIncident.location}
                className="w-full h-full object-cover opacity-80"
              />
              <div className="absolute top-2 left-2 px-2 py-0.5 rounded bg-error-container text-on-error-container font-telemetry-sm text-telemetry-sm font-bold">
                AI CONFIDENCE: {reviewIncident.confidence}%
              </div>
              <div className="absolute bottom-2 left-2 px-2 py-0.5 rounded bg-surface-container-lowest/90 text-primary font-telemetry-sm text-telemetry-sm">
                {reviewIncident.cameraId} • {reviewIncident.coords}
              </div>
            </div>

            <p className="font-body-md text-body-md text-on-surface-variant">
              {reviewIncident.description}
            </p>

            <div className="flex items-center justify-end gap-space-sm pt-2">
              <button
                type="button"
                onClick={() => handleDismissIncident(reviewIncident.id)}
                className="px-4 py-2 rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest font-telemetry-sm text-telemetry-sm flex items-center gap-1.5"
              >
                <XCircle className="w-4 h-4 text-on-surface-variant" /> Dismiss False Positive
              </button>
              <button
                type="button"
                onClick={() => handleVerifyIncident(reviewIncident.id)}
                className="px-4 py-2 rounded-lg bg-primary text-on-primary font-telemetry-sm text-telemetry-sm font-bold hover:brightness-110 flex items-center gap-1.5"
              >
                <Check className="w-4 h-4" /> Verify &amp; Dispatch 108/112
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
