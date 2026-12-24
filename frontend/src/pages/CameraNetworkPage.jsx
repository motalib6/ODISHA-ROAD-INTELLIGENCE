import React, { useState } from 'react';
import {
  Video,
  RefreshCw,
  SlidersHorizontal,
  Download,
  Bot,
  AlertTriangle,
  WifiOff,
  Search,
  Plus,
  Minus,
  LocateFixed,
  ExternalLink,
  Radar,
  Camera,
  Copy,
  Car,
  GitBranch,
  HardHat,
  Gauge,
  CloudSun,
  RotateCcw,
  Wrench,
  FileJson,
  CheckCircle2,
  Cpu,
  Network,
  Sparkles,
  Cable,
} from 'lucide-react';
import {
  CAMERA_NODES,
  CAMERA_FILTER_TABS,
  CORRIDOR_OPTIONS,
  FIELD_DISPATCH_WORK_ORDERS,
} from '../data/mockTrafficData';

export default function CameraNetworkPage() {
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCorridor, setSelectedCorridor] = useState('All Bhubaneswar Corridors');
  const [mapLayer, setMapLayer] = useState('fov'); // 'gis' | 'fov' | 'thermal' | 'mesh'
  const [mapZoom, setMapZoom] = useState(1);
  const [selectedCamId, setSelectedCamId] = useState('CAM-BBSR-012');
  const [workOrders, setWorkOrders] = useState(FIELD_DISPATCH_WORK_ORDERS);
  const [toast, setToast] = useState(null);

  const [cvConfig, setCvConfig] = useState({
    yolo: true,
    bytetrack: true,
    helmet: true,
    speedVector: true,
  });

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const filteredCameras = CAMERA_NODES.filter((cam) => {
    if (activeTab === 'online' && cam.status !== 'online') return false;
    if (activeTab === 'degraded' && cam.status !== 'degraded') return false;
    if (activeTab === 'offline' && cam.status !== 'offline') return false;
    if (activeTab === 'ptz' && !cam.isPtz) return false;

    if (
      selectedCorridor !== 'All Bhubaneswar Corridors' &&
      cam.corridor !== selectedCorridor
    ) {
      return false;
    }

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      return (
        cam.id.toLowerCase().includes(q) ||
        cam.shortId.toLowerCase().includes(q) ||
        cam.name.toLowerCase().includes(q) ||
        cam.corridor.toLowerCase().includes(q) ||
        cam.edgeNode.toLowerCase().includes(q)
      );
    }

    return true;
  });

  const selectedCam =
    CAMERA_NODES.find((c) => c.id === selectedCamId) || CAMERA_NODES[0];

  const handleCopyRtsp = () => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(selectedCam.rtspUrl).catch(() => {});
    }
    showToast(`Copied RTSP URI for ${selectedCam.id}`);
  };

  const handleExportJson = () => {
    const payload = JSON.stringify(
      {
        id: selectedCam.id,
        name: selectedCam.name,
        corridor: selectedCam.corridor,
        status: selectedCam.status,
        hardware: selectedCam.hardwareModel,
        processor: selectedCam.edgeProcessor,
        latencyMs: selectedCam.latencyMs,
        fps: selectedCam.fps,
        cvRuntime: cvConfig,
      },
      null,
      2
    );
    if (navigator.clipboard) {
      navigator.clipboard.writeText(payload).catch(() => {});
    }
    showToast(`Exported telemetry JSON for ${selectedCam.id} to clipboard.`);
  };

  const handleDispatchTicket = () => {
    const exists = workOrders.some((w) => w.title.includes(selectedCam.shortId));
    if (!exists) {
      setWorkOrders((prev) => [
        {
          id: `WO-${403 + prev.length}`,
          title: `${selectedCam.shortId} Diagnostic Check`,
          subtitle: `${selectedCam.shortName} • Operator Request`,
          eta: 'Queued (T-25m)',
          severity: 'tertiary',
          icon: 'wrench',
        },
        ...prev,
      ]);
    }
    showToast(`Field maintenance ticket dispatched for ${selectedCam.id}.`);
  };

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 px-4 py-3 rounded-xl bg-surface-container-highest/95 backdrop-blur-xl border border-primary/40 shadow-2xl flex items-center gap-2 font-telemetry-sm text-telemetry-sm text-on-surface">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {/* Top Command Notice & Metadata Header */}
      <div className="flex flex-col gap-space-sm mb-space-lg">
        {/* Notice Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 px-space-md py-space-xs rounded-xl bg-surface-container-high/80 backdrop-blur-xl shadow-md">
          <div className="flex items-center gap-space-sm flex-wrap min-w-0">
            <span className="relative flex h-2.5 w-2.5 shrink-0">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-primary" />
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase tracking-wider">
              DEMO SIMULATION ACTIVE • 190 EDGE AI OPTICAL NODES MAPPED • SYNTHETIC SENSOR TELEMETRY FOR NATIONAL HACKATHON PRESENTATION
            </span>
          </div>
          <div className="hidden md:flex items-center gap-space-md font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span className="flex items-center gap-space-xs">
              <Network className="w-3.5 h-3.5 text-secondary" /> Urban Pilot: BBSR Zone 01-04
            </span>
            <span className="text-outline-variant">|</span>
            <span className="flex items-center gap-space-xs">
              <Cpu className="w-3.5 h-3.5 text-tertiary" /> Simulated edge runtime (demo)
            </span>
          </div>
        </div>

        {/* Title & Context Area */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-space-md pt-space-xs">
          <div>
            <div className="flex items-center gap-space-xs text-primary mb-space-xs">
              <Video className="w-4 h-4" />
              <span className="font-badge-label text-badge-label uppercase tracking-widest text-primary">
                Edge Sensing Grid • Tier 3 Telemetry
              </span>
            </div>
            <h1 className="font-headline-xl text-headline-xl text-on-surface tracking-tight">
              AI Camera Network &amp; Edge Sensor Infrastructure
            </h1>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-4xl mt-1">
              Geospatial deployment, node health diagnostics, and computer-vision stream configuration across Bhubaneswar Urban Pilot Zone.
            </p>
          </div>

          {/* Action Pill Group */}
          <div className="flex flex-wrap items-center gap-space-xs self-start lg:self-auto bg-surface-container-low/90 backdrop-blur-xl p-space-xs rounded-xl shadow-sm">
            <button
              type="button"
              onClick={() =>
                showToast('Fleet diagnostics polled: 184 Online, 4 Degraded, 2 Offline.')
              }
              className="flex items-center gap-space-xs px-space-sm py-space-xs rounded-lg bg-primary-container text-on-primary-container font-title-sm text-title-sm hover:opacity-90 transition-opacity"
            >
              <RefreshCw className="w-4 h-4" />
              <span>Poll Fleet Diagnostics</span>
            </button>
            <button
              type="button"
              onClick={() =>
                showToast('Batch INT8 calibration queued across 48 PTZ Dynamic nodes.')
              }
              className="flex items-center gap-space-xs px-space-sm py-space-xs rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest transition-colors font-title-sm text-title-sm"
            >
              <SlidersHorizontal className="w-4 h-4" />
              <span>Batch Calibration</span>
            </button>
            <button
              type="button"
              onClick={handleExportJson}
              className="p-space-xs rounded-lg bg-surface-container-high text-on-surface-variant hover:text-on-surface transition-colors"
              title="Export Fleet Telemetry"
            >
              <Download className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* KPI Metric Overview Cards (4 Bento Grid) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-space-md mb-space-lg">
        {/* Card 1: Total Deployed */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container-low/70 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between">
          <div className="absolute -right-6 -bottom-6 w-24 h-24 bg-primary/10 rounded-full blur-2xl pointer-events-none" />
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant">
                TOTAL CAMERAS DEPLOYED
              </span>
              <span className="font-badge-label text-badge-label text-secondary mt-0.5">
                96.8% Fleet Health
              </span>
            </div>
            <div className="p-space-xs rounded-lg bg-surface-container-high text-primary">
              <Video className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-space-md flex items-baseline justify-between">
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg-mobile text-on-surface">190</span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">Nodes</span>
            </div>
            <span className="font-telemetry-sm text-telemetry-sm px-space-xs py-0.5 rounded bg-secondary/15 text-secondary font-semibold">
              184 Online
            </span>
          </div>
          <div className="mt-space-sm w-full h-4 flex items-end gap-1">
            <div className="flex-1 bg-secondary/30 h-3 rounded-full" />
            <div className="flex-1 bg-secondary/40 h-3.5 rounded-full" />
            <div className="flex-1 bg-secondary/50 h-3 rounded-full" />
            <div className="flex-1 bg-secondary/60 h-4 rounded-full" />
            <div className="flex-1 bg-secondary/70 h-3.5 rounded-full" />
            <div className="flex-1 bg-secondary h-4 rounded-full" />
          </div>
        </div>

        {/* Card 2: Edge AI Inference */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container-low/70 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between">
          <div className="absolute -right-6 -bottom-6 w-24 h-24 bg-secondary/10 rounded-full blur-2xl pointer-events-none" />
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant">
                ACTIVE EDGE AI INFERENCE
              </span>
              <span className="font-badge-label text-badge-label text-primary mt-0.5">
                YOLOv8 INT8 + ByteTrack
              </span>
            </div>
            <div className="p-space-xs rounded-lg bg-surface-container-high text-secondary">
              <Bot className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-space-md flex items-baseline justify-between">
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg-mobile text-on-surface">184</span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">Streams</span>
            </div>
            <span className="font-telemetry-sm text-telemetry-sm px-space-xs py-0.5 rounded bg-primary/15 text-primary font-semibold">
              Avg Latency 16ms
            </span>
          </div>
          <div className="mt-space-sm flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>FPS Stability: 99.4%</span>
            <span className="text-secondary font-semibold">2,840 vps</span>
          </div>
        </div>

        {/* Card 3: Degraded / Maintenance */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container-low/70 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between">
          <div className="absolute -right-6 -bottom-6 w-24 h-24 bg-tertiary/10 rounded-full blur-2xl pointer-events-none" />
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant">
                MAINTENANCE / DEGRADED
              </span>
              <span className="font-badge-label text-badge-label text-tertiary mt-0.5">
                Optical Glare / Lens Wash
              </span>
            </div>
            <div className="p-space-xs rounded-lg bg-surface-container-high text-tertiary">
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-space-md flex items-baseline justify-between">
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg-mobile text-tertiary">04</span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">Nodes</span>
            </div>
            <span className="font-telemetry-sm text-telemetry-sm px-space-xs py-0.5 rounded bg-tertiary/20 text-tertiary font-semibold">
              Auto Compensating
            </span>
          </div>
          <div className="mt-space-sm flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>CAM-015 Master Canteen</span>
            <span className="text-tertiary">3 Tickets Queued</span>
          </div>
        </div>

        {/* Card 4: Offline Nodes */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container-low/70 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between">
          <div className="absolute -right-6 -bottom-6 w-24 h-24 bg-error/10 rounded-full blur-2xl pointer-events-none" />
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant">
                OFFLINE / UNREACHABLE
              </span>
              <span className="font-badge-label text-badge-label text-error mt-0.5">
                Cellular Polling Fallback
              </span>
            </div>
            <div className="p-space-xs rounded-lg bg-surface-container-high text-error">
              <WifiOff className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-space-md flex items-baseline justify-between">
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg-mobile text-error">02</span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">Nodes</span>
            </div>
            <span className="font-telemetry-sm text-telemetry-sm px-space-xs py-0.5 rounded bg-error-container text-on-error-container font-semibold">
              Critical Ping
            </span>
          </div>
          <div className="mt-space-sm flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>CAM-021 Vani Vihar NH-16</span>
            <span className="text-error">Signal Lost 14m</span>
          </div>
        </div>
      </div>

      {/* Filter & Query Control Deck */}
      <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-space-md p-space-sm rounded-xl bg-surface-container-low/80 backdrop-blur-xl shadow-sm mb-space-lg">
        {/* Category Tabs */}
        <div className="flex items-center gap-1 overflow-x-auto pb-1 lg:pb-0">
          {CAMERA_FILTER_TABS.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`px-space-sm py-1.5 rounded-lg font-title-sm text-title-sm whitespace-nowrap transition-colors flex items-center gap-1.5 ${
                  isActive
                    ? 'bg-primary-container text-on-primary-container'
                    : 'text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high'
                }`}
              >
                {tab.dot && <span className={`h-2 w-2 rounded-full ${tab.dot}`} />}
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Corridor & Query Inputs */}
        <div className="flex items-center gap-space-sm flex-wrap sm:flex-nowrap">
          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 absolute left-space-sm top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter ID (e.g. CAM-012), node..."
              className="w-full bg-surface-container-high text-on-surface placeholder:text-on-surface-variant pl-8 pr-space-sm py-1.5 rounded-lg font-body-sm text-body-sm focus:outline-none focus:bg-surface-container-highest"
            />
          </div>
          <select
            value={selectedCorridor}
            onChange={(e) => setSelectedCorridor(e.target.value)}
            className="w-full sm:w-56 bg-surface-container-high text-on-surface font-body-sm text-body-sm px-space-sm py-1.5 rounded-lg cursor-pointer focus:outline-none"
          >
            {CORRIDOR_OPTIONS.map((cor) => (
              <option key={cor} value={cor}>
                {cor}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Main 2-Column Command Workspace */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-space-lg mb-space-xl">
        {/* LEFT / CENTER COLUMN (GIS Map + Stream Cards) */}
        <div className="xl:col-span-8 flex flex-col gap-space-lg">
          {/* 1. Interactive Geospatial Bhubaneswar CCTV Map Canvas */}
          <div className="relative rounded-2xl bg-surface-container-lowest overflow-hidden shadow-xl min-h-[500px] flex flex-col">
            {/* Map Header HUD Controls Overlay */}
            <div className="absolute top-space-md left-space-md right-space-md z-20 flex flex-wrap items-center justify-between gap-space-sm pointer-events-none">
              <div className="flex items-center gap-1 p-space-xs rounded-xl bg-surface-container-lowest/85 backdrop-blur-xl pointer-events-auto shadow-md">
                {[
                  { id: 'gis', label: 'GIS Optical' },
                  { id: 'fov', label: 'FOV Cones (Active)' },
                  { id: 'thermal', label: 'Thermal / IR' },
                  { id: 'mesh', label: 'Topology Mesh' },
                ].map((layer) => (
                  <button
                    key={layer.id}
                    type="button"
                    onClick={() => setMapLayer(layer.id)}
                    className={`px-space-xs py-1 rounded font-telemetry-sm text-telemetry-sm transition-colors ${
                      mapLayer === layer.id
                        ? 'bg-primary-container text-on-primary-container font-semibold'
                        : 'text-on-surface-variant hover:text-on-surface'
                    }`}
                  >
                    {layer.label}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-space-xs pointer-events-auto">
                <div className="px-space-sm py-1 rounded-lg bg-surface-container-lowest/85 backdrop-blur-xl font-telemetry-sm text-telemetry-sm text-on-surface flex items-center gap-space-xs shadow-md">
                  <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
                  <span>{selectedCam.coords}</span>
                </div>
                <div className="flex items-center bg-surface-container-lowest/85 backdrop-blur-xl rounded-lg p-0.5 shadow-md">
                  <button
                    type="button"
                    onClick={() => setMapZoom((z) => Math.min(1.3, +(z + 0.1).toFixed(1)))}
                    className="p-1 text-on-surface-variant hover:text-on-surface transition-colors"
                    title="Zoom In"
                  >
                    <Plus className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setMapZoom((z) => Math.max(0.85, +(z - 0.1).toFixed(1)))}
                    className="p-1 text-on-surface-variant hover:text-on-surface transition-colors"
                    title="Zoom Out"
                  >
                    <Minus className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setMapZoom(1)}
                    className="p-1 text-on-surface-variant hover:text-on-surface transition-colors"
                    title="Center View"
                  >
                    <LocateFixed className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>

            {/* Geospatial Canvas Visualization */}
            <div className="relative w-full h-[520px] bg-surface-container-lowest overflow-hidden flex items-center justify-center select-none">
              <div
                className="relative w-full h-full transition-transform duration-300"
                style={{ transform: `scale(${mapZoom})` }}
              >
                <svg
                  className="absolute inset-0 w-full h-full opacity-30"
                  viewBox="0 0 900 520"
                  preserveAspectRatio="none"
                  xmlns="http://www.w3.org/2000/svg"
                >
                  <defs>
                    <pattern height="40" id="bbsr-grid" patternUnits="userSpaceOnUse" width="40">
                      <path
                        d="M 40 0 L 0 0 0 40"
                        fill="none"
                        stroke="#4cd7f5"
                        strokeOpacity="0.25"
                        strokeWidth="0.5"
                      />
                    </pattern>
                    <radialGradient cx="50%" cy="50%" id="cityGlow" r="50%">
                      <stop offset="0%" stopColor="#12b8d5" stopOpacity="0.18" />
                      <stop offset="100%" stopColor="#091422" stopOpacity="0" />
                    </radialGradient>
                  </defs>
                  <rect fill="url(#bbsr-grid)" height="100%" width="100%" />
                  <circle cx="52%" cy="48%" fill="url(#cityGlow)" r="280" />

                  {/* Roadway Corridors */}
                  <path
                    className="opacity-90"
                    d="M 50 480 Q 300 360 480 280 T 820 120"
                    fill="none"
                    stroke="#4cd7f5"
                    strokeDasharray="6,4"
                    strokeLinecap="round"
                    strokeWidth="3"
                  />
                  <path
                    className="opacity-80"
                    d="M 320 520 L 440 240 L 520 80"
                    fill="none"
                    stroke="#4fdbc8"
                    strokeLinecap="round"
                    strokeWidth="2.5"
                  />
                  <path
                    className="opacity-80"
                    d="M 160 420 Q 340 320 620 180 T 780 60"
                    fill="none"
                    stroke="#4cd7f5"
                    strokeLinecap="round"
                    strokeWidth="2"
                  />
                  <path
                    className="opacity-80"
                    d="M 480 280 L 740 380 L 860 410"
                    fill="none"
                    stroke="#ffb955"
                    strokeLinecap="round"
                    strokeWidth="2.5"
                  />

                  {/* Topology Mesh links when mesh layer active */}
                  {mapLayer === 'mesh' && (
                    <path
                      d="M 160 420 L 390 360 L 440 240 L 540 290 L 620 220 L 690 100"
                      fill="none"
                      stroke="#aaedff"
                      strokeDasharray="3,5"
                      strokeWidth="1.5"
                      opacity="0.7"
                    />
                  )}

                  {/* Translucent Camera FOV Wedges */}
                  {(mapLayer === 'fov' || mapLayer === 'thermal') &&
                    CAMERA_NODES.map(
                      (cam) =>
                        cam.fovPolygon && (
                          <polygon
                            key={`fov-${cam.id}`}
                            fill={mapLayer === 'thermal' ? '#ffb955' : cam.fovColor}
                            fillOpacity={cam.id === selectedCamId ? '0.28' : '0.16'}
                            points={cam.fovPolygon}
                          />
                        )
                    )}
                </svg>

                {/* Interactive Node Anchors */}
                {CAMERA_NODES.map((cam) => {
                  const isSelected = cam.id === selectedCamId;
                  const leftPct = `${(cam.mapPos.x / 900) * 100}%`;
                  const topPct = `${(cam.mapPos.y / 520) * 100}%`;

                  const dotBg =
                    cam.status === 'offline'
                      ? 'bg-error shadow-[0_0_12px_#ffb4ab]'
                      : cam.status === 'degraded'
                      ? 'bg-tertiary'
                      : isSelected
                      ? 'bg-primary shadow-[0_0_12px_#4cd7f5]'
                      : 'bg-secondary';

                  return (
                    <div
                      key={cam.id}
                      onClick={() => setSelectedCamId(cam.id)}
                      style={{ left: leftPct, top: topPct }}
                      className={`absolute -translate-x-1/2 -translate-y-1/2 group cursor-pointer ${
                        isSelected ? 'z-30' : 'z-20'
                      }`}
                    >
                      <span className="relative flex h-7 w-7 items-center justify-center">
                        {(isSelected || cam.status !== 'online') && (
                          <span
                            className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-60 ${dotBg}`}
                          />
                        )}
                        <span className={`relative inline-flex rounded-full h-3.5 w-3.5 ${dotBg}`} />
                      </span>

                      {isSelected ? (
                        <div className="absolute bottom-7 left-1/2 -translate-x-1/2 whitespace-nowrap p-space-xs px-space-sm rounded-lg bg-surface-container-lowest/95 backdrop-blur-xl border border-primary/40 shadow-xl flex flex-col gap-0.5 pointer-events-none">
                          <div className="flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm">
                            <span className="px-1 rounded bg-primary text-on-primary font-bold">
                              SELECTED
                            </span>
                            <span className="text-primary font-bold">{cam.id}</span>
                            <span className="text-secondary font-semibold">{cam.accuracy} ACC</span>
                          </div>
                          <span className="font-body-sm text-body-sm text-on-surface">
                            {cam.name}
                          </span>
                          <div className="flex items-center gap-2 font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                            <span>RTSP 4K • {cam.fps} FPS</span>
                            <span>•</span>
                            <span className="text-secondary">Latency: {cam.latencyMs}ms</span>
                          </div>
                        </div>
                      ) : (
                        <div className="hidden group-hover:flex absolute top-6 left-1/2 -translate-x-1/2 whitespace-nowrap p-1 px-2 rounded bg-surface-container-high text-on-surface font-telemetry-sm text-telemetry-sm shadow-md">
                          {cam.shortId} {cam.shortName} ({cam.status === 'offline' ? 'OFFLINE' : `${cam.fps} FPS`})
                        </div>
                      )}
                    </div>
                  );
                })}

                {/* Landmarks Labels */}
                <span className="absolute left-[14%] top-[85%] font-telemetry-sm text-telemetry-sm text-outline tracking-wider uppercase pointer-events-none">
                  Khandagiri Sq.
                </span>
                <span className="absolute left-[44%] top-[41%] font-telemetry-sm text-telemetry-sm text-outline tracking-wider uppercase pointer-events-none">
                  Jayadev Vihar
                </span>
                <span className="absolute left-[69%] top-[47%] font-telemetry-sm text-telemetry-sm text-outline tracking-wider uppercase pointer-events-none">
                  Rasulgarh NH-16
                </span>
                <span className="absolute left-[38%] top-[74%] font-telemetry-sm text-telemetry-sm text-outline tracking-wider uppercase pointer-events-none">
                  Master Canteen
                </span>
                <span className="absolute left-[77%] top-[14%] font-telemetry-sm text-telemetry-sm text-outline tracking-wider uppercase pointer-events-none">
                  Patia KIIT Sq.
                </span>
              </div>
            </div>

            {/* Map Footer Legend Bar */}
            <div className="p-space-sm px-space-md bg-surface-container-low/90 backdrop-blur-xl flex flex-wrap items-center justify-between gap-space-sm text-on-surface-variant font-telemetry-sm text-telemetry-sm">
              <div className="flex flex-wrap items-center gap-space-md">
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-primary" /> Online Node (&lt;20ms)
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-secondary" /> High-Flow Arterial
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-tertiary" /> Optical / Lens Glare
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-error" /> Signal Severed
                </span>
              </div>
              <div className="flex items-center gap-space-sm flex-wrap min-w-0">
                <span>
                  RTSP City Mesh: <strong className="text-secondary">Active</strong>
                </span>
                <span>•</span>
                <span>
                  Cluster Density: <strong className="text-on-surface">Auto-Resolved (12 Clusters)</strong>
                </span>
              </div>
            </div>
          </div>

          {/* 2. Camera Node Grid / Stream Preview Cards */}
          <div className="flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <span className="font-headline-md text-headline-md text-on-surface">
                  Live Edge Feeds &amp; Optical Units
                </span>
                <span className="px-space-xs py-0.5 rounded-full bg-surface-container-high font-telemetry-sm text-telemetry-sm text-secondary font-semibold">
                  {filteredCameras.length} of 190 Shown
                </span>
              </div>
              <button
                type="button"
                onClick={() => showToast('Video Wall expanded view synchronized with Node Cluster 01.')}
                className="text-primary hover:underline font-title-sm text-title-sm flex items-center gap-1"
              >
                <span>Expand Full Video Wall</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </button>
            </div>

            {filteredCameras.length === 0 ? (
              <div className="rounded-xl bg-surface-container-low/70 p-space-xl text-center text-on-surface-variant font-body-md">
                No cameras match the current filter criteria. Try clearing the search or selecting &quot;All Bhubaneswar Corridors&quot;.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-space-md">
                {filteredCameras.map((cam) => {
                  const isSelected = cam.id === selectedCamId;
                  const isDegraded = cam.status === 'degraded';
                  const isOffline = cam.status === 'offline';

                  return (
                    <div
                      key={cam.id}
                      onClick={() => setSelectedCamId(cam.id)}
                      className={`rounded-xl p-space-sm shadow-md cursor-pointer flex flex-col justify-between transition-all ${
                        isSelected
                          ? 'bg-surface-container/90 backdrop-blur-xl ring-2 ring-primary/60'
                          : 'bg-surface-container-low/70 backdrop-blur-xl hover:bg-surface-container/90'
                      }`}
                    >
                      <div className="flex items-start justify-between mb-space-xs">
                        <div className="min-w-0">
                          <span
                            className={`font-telemetry-sm text-telemetry-sm px-1.5 py-0.5 rounded font-bold inline-block ${
                              isOffline
                                ? 'bg-error-container text-on-error-container'
                                : isDegraded
                                ? 'bg-tertiary/20 text-tertiary'
                                : isSelected
                                ? 'bg-primary/20 text-primary'
                                : 'bg-surface-container-high text-on-surface'
                            }`}
                          >
                            {cam.id}
                            {isSelected ? ' [SELECTED]' : isDegraded ? ' [DEGRADED]' : isOffline ? ' [OFFLINE]' : ''}
                          </span>
                          <h3 className="font-title-sm text-title-sm text-on-surface mt-1 truncate">
                            {cam.shortName}
                          </h3>
                        </div>
                        <span
                          className={`font-telemetry-sm text-telemetry-sm flex items-center gap-1 shrink-0 ${
                            isOffline
                              ? 'text-error'
                              : isDegraded
                              ? 'text-tertiary'
                              : 'text-secondary'
                          }`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${
                              isOffline
                                ? 'bg-error'
                                : isDegraded
                                ? 'bg-tertiary'
                                : 'bg-secondary'
                            }`}
                          />
                          {isOffline ? 'Signal Loss' : `${cam.fps} FPS`}
                        </span>
                      </div>

                      {isOffline ? (
                        <div className="relative w-full h-32 rounded-lg bg-surface-container-lowest overflow-hidden my-space-xs flex flex-col items-center justify-center p-space-sm text-center">
                          <WifiOff className="w-8 h-8 text-outline-variant mb-1" />
                          <span className="font-telemetry-sm text-telemetry-sm text-error">
                            Packet Dropout &gt; 99%
                          </span>
                          <span className="font-body-sm text-[11px] text-on-surface-variant">
                            Last ping 14m ago via Cell Fallback
                          </span>
                        </div>
                      ) : (
                        <div className="relative w-full h-32 rounded-lg bg-surface-container-lowest overflow-hidden my-space-xs">
                          <img
                            className="w-full h-full object-cover opacity-80"
                            alt={cam.name}
                            src={cam.cardImageUrl}
                          />
                          {isDegraded ? (
                            <div className="absolute inset-0 bg-tertiary/10 flex items-center justify-center p-2 text-center">
                              <span className="px-2 py-1 rounded bg-surface-container-lowest/90 font-telemetry-sm text-tertiary text-xs">
                                {cam.badgeOverlay}
                              </span>
                            </div>
                          ) : (
                            <div className="absolute inset-0 pointer-events-none p-2 flex flex-col justify-between">
                              <div className="flex justify-between items-start">
                                <span className="font-telemetry-sm text-[10px] leading-tight px-1 rounded bg-primary text-on-primary font-bold">
                                  {cam.badgeOverlay}
                                </span>
                                <span className="font-telemetry-sm text-[10px] leading-tight px-1 rounded bg-surface-container-lowest/80 text-secondary">
                                  {cam.bitrate}
                                </span>
                              </div>
                              {cam.tagOverlay && (
                                <div className="self-end border border-primary/80 bg-primary/10 rounded px-1 text-[10px] font-telemetry-sm text-primary">
                                  {cam.tagOverlay}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      )}

                      <div className="flex items-center justify-between text-on-surface-variant font-telemetry-sm text-telemetry-sm pt-space-xs">
                        <span className="truncate">{cam.ptzSpec}</span>
                        <span
                          className={`font-semibold ${
                            isOffline
                              ? 'text-error'
                              : isDegraded
                              ? 'text-tertiary'
                              : 'text-primary'
                          }`}
                        >
                          {isOffline
                            ? '0.0 Mbps'
                            : isDegraded
                            ? '30 FPS (Degraded)'
                            : `Inference: ${Math.round(cam.inferenceMs)}ms`}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT SIDEBAR COLUMN (Detailed Node Inspector & Fleet Summary) */}
        <div className="xl:col-span-4 flex flex-col gap-space-lg">
          {/* 1. Detailed Camera Inspection Panel */}
          <div className="rounded-2xl bg-surface-container/90 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-md relative overflow-hidden">
            <div className="absolute -top-12 -right-12 w-32 h-32 bg-primary/10 rounded-full blur-3xl pointer-events-none" />

            <div className="flex items-start justify-between">
              <div className="flex flex-col">
                <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm text-primary mb-1">
                  <Radar className="w-3.5 h-3.5" />
                  <span>NODE INSPECTION CONSOLE</span>
                </div>
                <h2 className="font-headline-lg text-headline-lg text-on-surface font-bold">
                  {selectedCam.id}
                </h2>
                <span className="font-body-sm text-body-sm text-on-surface-variant">
                  {selectedCam.name}
                </span>
              </div>
              <span
                className={`px-space-xs py-1 rounded-full font-telemetry-sm text-telemetry-sm flex items-center gap-1 font-semibold ${
                  selectedCam.status === 'offline'
                    ? 'bg-error-container text-on-error-container'
                    : 'bg-secondary/15 text-secondary'
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    selectedCam.status === 'offline' ? 'bg-error' : 'bg-secondary'
                  }`}
                />
                {selectedCam.status === 'offline' ? 'Offline' : '99.8% Core'}
              </span>
            </div>

            {/* Live Micro-Viewport */}
            <div className="relative rounded-xl overflow-hidden bg-surface-container-lowest shadow-md h-48 flex items-center justify-center">
              {selectedCam.status === 'offline' ? (
                <div className="flex flex-col items-center justify-center text-center p-4">
                  <WifiOff className="w-10 h-10 text-error mb-2" />
                  <span className="font-telemetry-sm text-telemetry-sm text-error font-bold">
                    STREAM UNREACHABLE
                  </span>
                  <span className="font-body-sm text-body-sm text-on-surface-variant mt-1">
                    Cellular fallback ping active • Last frame 14m ago
                  </span>
                </div>
              ) : (
                <>
                  <img
                    className="w-full h-full object-cover"
                    alt={selectedCam.name}
                    src={selectedCam.inspectImageUrl}
                  />
                  <div className="absolute inset-0 p-space-sm flex flex-col justify-between bg-gradient-to-t from-surface-container-lowest/90 via-transparent to-surface-container-lowest/60 pointer-events-none">
                    <div className="flex items-center justify-between font-telemetry-sm text-telemetry-sm">
                      <span className="px-space-xs py-0.5 rounded bg-surface-container-lowest/80 text-primary font-bold">
                        LIVE • 4K STREAM
                      </span>
                      <span className="px-space-xs py-0.5 rounded bg-surface-container-lowest/80 text-on-surface">
                        {selectedCam.fps} FPS • {selectedCam.latencyMs}ms
                      </span>
                    </div>
                    <div className="flex items-end justify-between">
                      <div className="flex flex-col font-telemetry-sm text-[11px] text-secondary">
                        <span>Bitrate: {selectedCam.bitrateDetail}</span>
                        <span>
                          Jitter: {selectedCam.jitter} • Loss: {selectedCam.packetDrop}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => showToast(`Snapshot saved for ${selectedCam.id}.`)}
                        className="pointer-events-auto p-1.5 rounded-lg bg-surface-container-high/85 text-on-surface hover:text-primary transition-colors flex items-center gap-1 font-telemetry-sm text-telemetry-sm"
                      >
                        <Camera className="w-3.5 h-3.5" />
                        <span>Snapshot</span>
                      </button>
                    </div>
                  </div>
                </>
              )}
            </div>

            {/* Hardware & Network Telemetry Specs */}
            <div className="rounded-xl bg-surface-container-low/80 p-space-sm flex flex-col gap-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant tracking-wider">
                HARDWARE SPECIFICATIONS &amp; NETWORK ROUTE
              </span>
              <div className="grid grid-cols-2 gap-space-xs pt-1 font-body-sm text-body-sm">
                <div className="flex flex-col">
                  <span className="text-on-surface-variant font-telemetry-sm text-[11px]">
                    Hardware Model
                  </span>
                  <span className="text-on-surface font-medium truncate">
                    {selectedCam.hardwareModel}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-on-surface-variant font-telemetry-sm text-[11px]">
                    Edge Processor
                  </span>
                  <span className="text-secondary font-medium truncate">
                    {selectedCam.edgeProcessor}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-on-surface-variant font-telemetry-sm text-[11px]">
                    Current Heading
                  </span>
                  <span className="text-on-surface font-medium truncate">
                    {selectedCam.headingDetail}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-on-surface-variant font-telemetry-sm text-[11px]">
                    Uplink Layer
                  </span>
                  <span className="text-on-surface font-medium truncate">
                    {selectedCam.uplinkLayer}
                  </span>
                </div>
              </div>

              {/* RTSP URL string display */}
              <div className="mt-space-xs p-space-xs rounded bg-surface-container-lowest font-telemetry-sm text-telemetry-sm text-primary flex items-center justify-between">
                <span className="truncate select-all">{selectedCam.rtspUrl}</span>
                <button
                  type="button"
                  onClick={handleCopyRtsp}
                  className="text-on-surface-variant hover:text-on-surface ml-2 shrink-0"
                  title="Copy RTSP link"
                >
                  <Copy className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Edge Computer-Vision Model Config & Toggles */}
            <div className="flex flex-col gap-space-xs">
              <div className="flex items-center justify-between">
                <span className="font-telemetry-sm text-telemetry-sm uppercase text-on-surface-variant tracking-wider">
                  EDGE CV MODEL INFERENCE RUNTIME
                </span>
                <span className="font-telemetry-sm text-[11px] text-secondary">
                  INT8 Accelerated
                </span>
              </div>
              <div className="flex flex-col gap-1.5 pt-1">
                {[
                  {
                    key: 'yolo',
                    label: 'YOLOv8 Vehicular Classifier',
                    icon: Car,
                  },
                  {
                    key: 'bytetrack',
                    label: 'ByteTrack Multi-Object Tracker',
                    icon: GitBranch,
                  },
                  {
                    key: 'helmet',
                    label: 'Automated Helmet Compliance',
                    icon: HardHat,
                  },
                  {
                    key: 'speedVector',
                    label: 'Speed Deceleration Vector Engine',
                    icon: Gauge,
                  },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <label
                      key={item.key}
                      className="flex items-center justify-between p-space-xs px-space-sm rounded-lg bg-surface-container-low hover:bg-surface-container-high transition-colors cursor-pointer"
                    >
                      <div className="flex items-center gap-space-xs">
                        <Icon className="w-4 h-4 text-primary" />
                        <span className="font-body-sm text-body-sm text-on-surface font-medium">
                          {item.label}
                        </span>
                      </div>
                      <input
                        type="checkbox"
                        checked={cvConfig[item.key]}
                        onChange={() =>
                          setCvConfig((prev) => ({
                            ...prev,
                            [item.key]: !prev[item.key],
                          }))
                        }
                        className="accent-primary h-4 w-4 cursor-pointer"
                      />
                    </label>
                  );
                })}
                <div className="flex items-center justify-between p-space-xs px-space-sm rounded-lg bg-surface-container-low">
                  <div className="flex items-center gap-space-xs">
                    <CloudSun className="w-4 h-4 text-secondary" />
                    <span className="font-body-sm text-body-sm text-on-surface font-medium">
                      Glare &amp; Raindrop Compensation
                    </span>
                  </div>
                  <span className="font-telemetry-sm text-[11px] text-secondary font-semibold uppercase">
                    Auto Active
                  </span>
                </div>
              </div>
            </div>

            {/* Node Diagnostic Action Buttons */}
            <div className="grid grid-cols-2 gap-space-xs pt-space-xs">
              <button
                type="button"
                onClick={() =>
                  showToast(`Remote PTZ gimbal lock acquired for ${selectedCam.id}.`)
                }
                className="flex items-center justify-center gap-1.5 p-space-xs px-space-sm rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest transition-colors font-title-sm text-title-sm"
              >
                <Video className="w-4 h-4 text-primary" />
                <span>Remote PTZ</span>
              </button>
              <button
                type="button"
                onClick={() =>
                  showToast(`Edge container restart signal sent to ${selectedCam.edgeNode}.`)
                }
                className="flex items-center justify-center gap-1.5 p-space-xs px-space-sm rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest transition-colors font-title-sm text-title-sm"
              >
                <RotateCcw className="w-4 h-4 text-tertiary" />
                <span>Reboot Container</span>
              </button>
              <button
                type="button"
                onClick={handleDispatchTicket}
                className="flex items-center justify-center gap-1.5 p-space-xs px-space-sm rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest transition-colors font-title-sm text-title-sm"
              >
                <Wrench className="w-4 h-4 text-secondary" />
                <span>Dispatch Ticket</span>
              </button>
              <button
                type="button"
                onClick={handleExportJson}
                className="flex items-center justify-center gap-1.5 p-space-xs px-space-sm rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container-highest transition-colors font-title-sm text-title-sm"
              >
                <FileJson className="w-4 h-4 text-outline" />
                <span>Export JSON</span>
              </button>
            </div>
          </div>

          {/* 2. Edge Fleet Health & Cluster Topology Summary */}
          <div className="rounded-2xl bg-surface-container-low/80 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <span className="font-headline-md text-headline-md text-on-surface">
                Mesh &amp; Fleet Analytics
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary font-semibold">
                12 Core Pods
              </span>
            </div>

            {/* Bandwidth Consumption Gauge */}
            <div className="rounded-xl bg-surface-container/70 p-space-sm flex flex-col gap-space-xs">
              <div className="flex items-center justify-between font-telemetry-sm text-telemetry-sm">
                <span className="text-on-surface-variant">Aggregate Stream Ingress</span>
                <span className="text-primary font-bold">2.84 Gbps / 4.0 Gbps</span>
              </div>
              <div className="w-full bg-surface-container-lowest h-2 rounded-full overflow-hidden flex">
                <div className="bg-primary h-full rounded-full" style={{ width: '71%' }} />
              </div>
              <div className="flex justify-between font-telemetry-sm text-[11px] text-on-surface-variant">
                <span>Capacity Util: 71.0%</span>
                <span>Peak Ceiling: 4.0 Gbps</span>
              </div>
            </div>

            {/* Maintenance Queue Mini-List */}
            <div className="flex flex-col gap-space-xs">
              <div className="flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                <span className="uppercase tracking-wider">ACTIVE FIELD DISPATCH WORK-ORDERS</span>
                <span className="text-tertiary">{workOrders.length} Queued</span>
              </div>

              {workOrders.map((order) => {
                const isErr = order.severity === 'error';
                const Icon = order.icon === 'cable' ? Cable : order.icon === 'wrench' ? Wrench : Sparkles;
                return (
                  <div
                    key={order.id}
                    className="p-space-xs px-space-sm rounded-lg bg-surface-container/60 flex items-center justify-between text-body-sm"
                  >
                    <div className="flex items-center gap-space-xs min-w-0">
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          isErr ? 'text-error' : 'text-tertiary'
                        }`}
                      />
                      <div className="flex flex-col min-w-0">
                        <span className="text-on-surface font-medium leading-tight truncate">
                          {order.title}
                        </span>
                        <span className="text-on-surface-variant font-telemetry-sm text-[11px] truncate">
                          {order.subtitle}
                        </span>
                      </div>
                    </div>
                    <span
                      className={`font-telemetry-sm text-telemetry-sm font-semibold shrink-0 ml-2 ${
                        isErr ? 'text-error' : 'text-tertiary'
                      }`}
                    >
                      {order.eta}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Firmware Compliance Footer */}
            <div className="pt-space-xs border-t border-outline-variant/30 flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <div className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-secondary" />
                <span className="text-on-surface">v4.2.0-ST Odisha AI Container</span>
              </div>
              <span className="text-secondary font-semibold">100% Synced</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
