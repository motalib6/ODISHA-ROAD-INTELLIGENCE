import React, { useState, useEffect } from 'react';
import {
  LayoutGrid,
  Rows3,
  Grid3x3,
  Gauge,
  Activity,
  Camera,
  Maximize2,
  Minimize2,
  Cpu,
  PieChart as PieChartIcon,
  AlertTriangle,
  PlusCircle,
  SlidersHorizontal,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  ArrowDown,
  RotateCcw,
  Bus,
  CheckCircle2,
  X,
} from 'lucide-react';
import {
  CAMERA_NODES,
  ACTIVE_EDGE_ANOMALIES,
} from '../data/mockTrafficData';

const TONE_STYLES = {
  primary: {
    box: 'bg-primary/10 shadow-[0_0_15px_rgba(76,215,245,0.3)]',
    dot: 'bg-primary',
    text: 'text-primary',
  },
  secondary: {
    box: 'bg-secondary/10 shadow-[0_0_15px_rgba(79,219,200,0.3)]',
    dot: 'bg-secondary',
    text: 'text-secondary',
  },
  'secondary-fixed': {
    box: 'bg-secondary-container/20 shadow-[0_0_12px_rgba(2,180,162,0.3)]',
    dot: 'bg-secondary-fixed',
    text: 'text-secondary-fixed',
  },
  tertiary: {
    box: 'bg-tertiary/10 shadow-[0_0_18px_rgba(255,185,85,0.35)]',
    dot: 'bg-tertiary',
    text: 'text-tertiary',
  },
  'primary-fixed': {
    box: 'bg-primary-fixed/10 shadow-[0_0_15px_rgba(170,237,255,0.25)]',
    dot: 'bg-primary-fixed',
    text: 'text-primary-fixed',
  },
};

export default function LiveTrafficPage() {
  const onlineCameras = CAMERA_NODES.filter((c) => c.status !== 'offline');
  const [viewMode, setViewMode] = useState('hero-strip'); // 'grid-2x2' | 'hero-strip' | 'matrix-3x3'
  const [selectedCamId, setSelectedCamId] = useState('CAM-BBSR-012');
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [selectedBox, setSelectedBox] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [toast, setToast] = useState(null);
  const [jitterTick, setJitterTick] = useState(0);

  const selectedCam =
    CAMERA_NODES.find((c) => c.id === selectedCamId) || CAMERA_NODES[0];

  const stripCameras = onlineCameras.filter((c) => c.id !== selectedCam.id).slice(0, 3);

  // 5-second live micro-telemetry refresh
  useEffect(() => {
    const timer = setInterval(() => {
      setJitterTick((t) => t + 1);
    }, 5000);
    return () => clearInterval(timer);
  }, []);

  const showToastMsg = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const handleSelectCamera = (camId) => {
    setSelectedCamId(camId);
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setSelectedBox(null);
  };

  const handlePan = (dx, dy) => {
    setPan((prev) => ({
      x: Math.max(-36, Math.min(36, prev.x + dx)),
      y: Math.max(-24, Math.min(24, prev.y + dy)),
    }));
  };

  // Subtle live jitter values
  const liveLatency = selectedCam.latencyMs + ((jitterTick % 3) - 1);
  const liveFlowRate = selectedCam.flowRate + ((jitterTick % 5) - 2) * 8;
  const liveOccupancy = Math.min(98, Math.max(12, selectedCam.occupancyIndex + ((jitterTick % 3) - 1)));
  const circumference = 314.16;
  const dashOffset = circumference * (1 - liveOccupancy / 100);

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 px-4 py-3 rounded-xl bg-surface-container-highest/95 backdrop-blur-xl border border-primary/40 shadow-2xl flex items-center gap-2 font-telemetry-sm text-telemetry-sm text-on-surface">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {/* Notice Scrim Bar */}
      <div className="relative w-full mb-space-md rounded-xl overflow-hidden bg-surface-container-high/60 backdrop-blur-xl p-space-sm px-space-md shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-space-sm">
          <div className="flex items-center gap-space-sm">
            <span className="flex h-2.5 w-2.5 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-secondary" />
            </span>
            <span className="font-telemetry-sm text-telemetry-sm uppercase tracking-wider text-secondary">
              DEMO SIMULATION ACTIVE • Recorded demonstration camera streams with synthetic YOLOv8 / ByteTrack telemetry. Not actual government CCTV.
            </span>
          </div>
          <div className="flex items-center gap-space-md">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              ENGINE: <span className="text-primary font-bold">TensorRT INT8 v10.2</span>
            </span>
            <span className="h-3 w-px bg-surface-variant" />
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              PIPELINE: SYNCHRONIZED
            </span>
          </div>
        </div>
      </div>

      {/* Screen Header & Operational Toolbar */}
      <div className="flex flex-col xl:flex-row xl:items-end justify-between gap-space-md mb-space-lg">
        <div className="flex flex-col gap-space-xs">
          <div className="flex items-center gap-space-xs">
            <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase tracking-widest">
              REAL-TIME PERCEPTION &amp; SURVEILLANCE
            </span>
            <span className="text-on-surface-variant text-telemetry-sm">•</span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary uppercase tracking-widest">
              PILOT: BHUBANESWAR URBAN ZONE
            </span>
          </div>
          <h1 className="font-headline-xl text-headline-xl text-on-surface tracking-tight">
            Live Traffic Monitoring &amp; AI Vision Matrix
          </h1>
          <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl">
            Multi-stream edge inference with YOLOv8 object classification, ByteTrack persistent trajectory IDs, and micro-junction telemetry analytics.
          </p>
        </div>

        {/* Control HUD Bar */}
        <div className="flex flex-wrap items-center gap-space-sm">
          {/* Mode Switcher */}
          <div className="flex items-center p-space-xs bg-surface-container-low/90 backdrop-blur-md rounded-lg shadow-sm">
            <button
              type="button"
              onClick={() => setViewMode('grid-2x2')}
              className={`px-space-sm py-space-xs rounded font-badge-label text-badge-label transition-all flex items-center gap-1 ${
                viewMode === 'grid-2x2'
                  ? 'bg-surface-container-highest text-primary shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              }`}
            >
              <LayoutGrid className="w-3.5 h-3.5" />
              Grid 2x2
            </button>
            <button
              type="button"
              onClick={() => setViewMode('hero-strip')}
              className={`px-space-sm py-space-xs rounded font-badge-label text-badge-label transition-all flex items-center gap-1 ${
                viewMode === 'hero-strip'
                  ? 'bg-surface-container-highest text-primary shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              }`}
            >
              <Rows3 className="w-3.5 h-3.5" />
              Focused Hero + Strip
            </button>
            <button
              type="button"
              onClick={() => setViewMode('matrix-3x3')}
              className={`px-space-sm py-space-xs rounded font-badge-label text-badge-label transition-all flex items-center gap-1 ${
                viewMode === 'matrix-3x3'
                  ? 'bg-surface-container-highest text-primary shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              }`}
            >
              <Grid3x3 className="w-3.5 h-3.5" />
              3x3 Matrix
            </button>
          </div>

          {/* Realtime Edge Telemetry Pills */}
          <div className="flex items-center gap-space-xs bg-surface-container-low/90 backdrop-blur-md px-space-sm py-space-xs rounded-lg shadow-sm">
            <Gauge className="w-4 h-4 text-secondary" />
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface">
              {selectedCam.fps} FPS • TensorRT INT8
            </span>
          </div>
          <div className="flex items-center gap-space-xs bg-surface-container-low/90 backdrop-blur-md px-space-sm py-space-xs rounded-lg shadow-sm">
            <Activity className="w-4 h-4 text-primary" />
            <span className="font-telemetry-sm text-telemetry-sm text-primary">
              {liveLatency}ms Edge Latency
            </span>
          </div>

          {/* Junction Dropdown Selection */}
          <select
            value={selectedCamId}
            onChange={(e) => handleSelectCamera(e.target.value)}
            className="bg-surface-container-high text-on-surface font-title-sm text-title-sm px-space-md py-space-xs rounded-lg cursor-pointer focus:outline-none shadow-sm"
          >
            {onlineCameras.map((cam) => (
              <option key={cam.id} value={cam.id}>
                Junction: {cam.shortName} [{cam.id}]
              </option>
            ))}
          </select>

          {/* Live REC Badge */}
          <div className="flex items-center gap-1.5 px-space-sm py-space-xs rounded-lg bg-error-container text-on-error-container font-telemetry-sm text-telemetry-sm">
            <span className="h-2 w-2 rounded-full bg-error animate-pulse" />
            <span>REC ACTIVE (H.265)</span>
          </div>
        </div>
      </div>

      {/* Main Workspace: Master-Detail Two-Column Command Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-space-lg items-start">
        {/* LEFT / CENTER HERO FEED AREA (Col 8 of 12) */}
        <div className="xl:col-span-8 flex flex-col gap-space-md">
          {viewMode === 'hero-strip' ? (
            <>
              {/* Primary Live Stream Container */}
              <div
                className={`relative w-full rounded-2xl overflow-hidden bg-surface-container-lowest shadow-2xl flex flex-col ${
                  isFullscreen ? 'fixed inset-4 z-50' : ''
                }`}
              >
                {/* Stream Top Glass HUD Bar */}
                <div className="absolute top-0 inset-x-0 z-30 flex flex-wrap items-center justify-between gap-2 p-space-md bg-gradient-to-b from-surface-container-lowest/90 via-surface-container-lowest/40 to-transparent pointer-events-none">
                  <div className="flex flex-col gap-0.5 pointer-events-auto">
                    <div className="flex items-center gap-space-xs">
                      <span className="px-space-xs py-0.5 rounded bg-primary/20 text-primary font-badge-label text-badge-label">
                        LIVE FEED
                      </span>
                      <span className="font-headline-md text-headline-md text-on-surface">
                        {selectedCam.shortId}: {selectedCam.name}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-space-md font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      <span>COORD: {selectedCam.coords}</span>
                      <span>HEADING: {selectedCam.heading}</span>
                      <span className="text-secondary">IR FLOOD: {selectedCam.irFlood}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-space-sm pointer-events-auto">
                    <div className="px-space-sm py-space-xs rounded-lg bg-surface-container/80 backdrop-blur-md flex items-center gap-space-sm font-telemetry-sm text-telemetry-sm">
                      <span className="text-on-surface-variant">
                        RTSP: <strong className="text-secondary">{selectedCam.bitrate}</strong>
                      </span>
                      <span className="text-on-surface-variant">
                        DROP: <strong className="text-primary">{selectedCam.packetDrop}</strong>
                      </span>
                      <span className="text-on-surface-variant">
                        NODE: <strong className="text-on-surface">{selectedCam.edgeNode}</strong>
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => showToastMsg(`Stream calibration tuned for ${selectedCam.id}.`)}
                      className="p-1.5 rounded-lg bg-surface-container/80 hover:bg-surface-container-high text-on-surface transition-colors"
                      title="Stream Settings"
                    >
                      <SlidersHorizontal className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Simulated CCTV Visual Feed & Vector Layer */}
                <div
                  className={`relative w-full ${
                    isFullscreen ? 'flex-1 min-h-0' : 'aspect-video min-h-[460px]'
                  } bg-surface-container-lowest overflow-hidden select-none`}
                >
                  <div
                    className="absolute inset-0 transition-transform duration-300"
                    style={{
                      transform: `scale(${zoom}) translate(${pan.x}px, ${pan.y}px)`,
                    }}
                  >
                    {/* Background Scene */}
                    <div
                      className="bg-cover bg-center absolute inset-0 opacity-50 mix-blend-screen scale-105"
                      style={{ backgroundImage: `url('${selectedCam.heroImageUrl}')` }}
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-surface-container-lowest via-transparent to-surface-container-lowest/30 pointer-events-none" />

                    {/* Surveillance Grid */}
                    <svg
                      className="absolute inset-0 w-full h-full pointer-events-none opacity-20"
                      xmlns="http://www.w3.org/2000/svg"
                    >
                      <defs>
                        <pattern height="40" id="surveillanceGrid" patternUnits="userSpaceOnUse" width="40">
                          <path
                            className="text-primary"
                            d="M 40 0 L 0 0 0 40"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="0.5"
                          />
                        </pattern>
                      </defs>
                      <rect fill="url(#surveillanceGrid)" height="100%" width="100%" />
                    </svg>

                    {/* Computer Vision Trajectory Vectors */}
                    <svg
                      className="absolute inset-0 w-full h-full pointer-events-none z-10"
                      viewBox="0 0 1000 562"
                    >
                      <path
                        d="M 330 380 Q 320 330 310 260"
                        fill="none"
                        opacity="0.8"
                        stroke="#4cd7f5"
                        strokeDasharray="4,4"
                        strokeWidth="2"
                      />
                      <circle cx="310" cy="260" fill="#4cd7f5" r="3" />
                      <path
                        d="M 520 440 Q 515 390 510 320"
                        fill="none"
                        opacity="0.8"
                        stroke="#4fdbc8"
                        strokeDasharray="4,4"
                        strokeWidth="2"
                      />
                      <circle cx="510" cy="320" fill="#4fdbc8" r="3" />
                      <path
                        d="M 210 340 L 195 240"
                        fill="none"
                        opacity="0.85"
                        stroke="#12b8d5"
                        strokeDasharray="3,3"
                        strokeWidth="2"
                      />
                      <circle cx="195" cy="240" fill="#12b8d5" r="2.5" />
                      <path
                        d="M 720 480 Q 730 400 740 310"
                        fill="none"
                        opacity="0.9"
                        stroke="#ffb955"
                        strokeDasharray="6,4"
                        strokeWidth="2.5"
                      />
                      <circle cx="740" cy="310" fill="#ffb955" r="4" />
                    </svg>

                    {/* REAL-TIME BOUNDING BOXES */}
                    {selectedCam.detections.map((det) => {
                      const style = TONE_STYLES[det.tone] || TONE_STYLES.primary;
                      const isInspected = selectedBox?.id === det.id;
                      return (
                        <div
                          key={det.id}
                          onClick={() => setSelectedBox(isInspected ? null : det)}
                          style={det.box}
                          className={`absolute pointer-events-auto cursor-pointer group z-20 ${
                            isInspected ? 'ring-2 ring-white rounded' : ''
                          }`}
                        >
                          <div className={`w-full h-full rounded ${style.box} relative`}>
                            <span className={`absolute -top-1 -left-1 w-2 h-2 ${style.dot} rounded-full`} />
                            <span className={`absolute -top-1 -right-1 w-2 h-2 ${style.dot} rounded-full`} />
                            <span className={`absolute -bottom-1 -left-1 w-2 h-2 ${style.dot} rounded-full`} />
                            <span className={`absolute -bottom-1 -right-1 w-2 h-2 ${style.dot} rounded-full`} />
                          </div>
                          <div className="absolute -top-7 left-0 whitespace-nowrap bg-surface-container-lowest/90 px-space-xs py-0.5 rounded shadow-lg backdrop-blur-md flex items-center gap-1.5 font-telemetry-sm text-telemetry-sm">
                            {det.ping && (
                              <span className={`h-1.5 w-1.5 rounded-full ${style.dot} animate-ping`} />
                            )}
                            {det.isBus && <Bus className="w-3 h-3 text-tertiary" />}
                            <span className={`${style.text} font-bold`}>{det.id}</span>
                            <span className="text-on-surface">{det.label}</span>
                            <span className="text-secondary">{det.speed}</span>
                            {det.badge ? (
                              <span className="px-1 rounded bg-secondary-container/50 text-secondary font-bold">
                                {det.badge}
                              </span>
                            ) : (
                              <span className="text-on-surface-variant font-normal">{det.confidence}</span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {/* Inspected Vehicle Pill */}
                  {selectedBox && (
                    <div className="absolute bottom-3 left-3 z-30 px-3 py-2 rounded-xl bg-surface-container-lowest/95 backdrop-blur-xl border border-primary/40 shadow-xl flex items-center gap-3 font-telemetry-sm text-telemetry-sm">
                      <span className="text-primary font-bold">TRACKING {selectedBox.id}</span>
                      <span className="text-on-surface">{selectedBox.label}</span>
                      <span className="text-secondary">{selectedBox.speed}</span>
                      <span className="text-on-surface-variant">Kalman Lock: Active</span>
                      <button
                        type="button"
                        onClick={() => setSelectedBox(null)}
                        className="text-on-surface-variant hover:text-on-surface"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  )}

                  {/* Crosshairs */}
                  <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none opacity-30 flex items-center justify-center">
                    <div className="w-16 h-16 rounded-full border border-primary/40 flex items-center justify-center">
                      <div className="w-1 h-3 bg-primary" />
                      <div className="h-1 w-3 bg-primary -ml-2 mr-2" />
                    </div>
                  </div>
                </div>

                {/* Stream Bottom Glass HUD / Controls Strip */}
                <div className="flex flex-wrap items-center justify-between gap-2 p-space-md bg-surface-container-low/95 backdrop-blur-xl">
                  <div className="flex flex-wrap items-center gap-space-md">
                    <div className="flex items-center gap-space-xs">
                      <Cpu className="w-4 h-4 text-primary" />
                      <span className="font-telemetry-sm text-telemetry-sm text-on-surface">
                        YOLOv8x-Traffic-v4
                      </span>
                    </div>
                    <span className="text-on-surface-variant text-telemetry-sm">•</span>
                    <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                      Inference: {selectedCam.inferenceMs}ms
                    </span>
                    <span className="text-on-surface-variant text-telemetry-sm">•</span>
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      ByteTrack v2.1 (Kalman Active)
                    </span>
                  </div>

                  {/* Interactive PTZ and Video Tools */}
                  <div className="flex flex-wrap items-center gap-space-sm">
                    {/* Digital Zoom Radios */}
                    <div className="flex items-center bg-surface-container p-0.5 rounded-lg font-telemetry-sm text-telemetry-sm">
                      {[1, 2, 4].map((z) => (
                        <button
                          key={z}
                          type="button"
                          onClick={() => setZoom(z)}
                          className={`px-space-xs py-0.5 rounded transition-colors ${
                            zoom === z
                              ? 'bg-primary text-on-primary font-bold'
                              : 'text-on-surface-variant hover:text-on-surface'
                          }`}
                        >
                          {z}x
                        </button>
                      ))}
                    </div>

                    {/* Mini PTZ Directional Pad */}
                    <div className="flex items-center gap-0.5 bg-surface-container px-space-xs py-0.5 rounded-lg">
                      <button
                        type="button"
                        onClick={() => handlePan(12, 0)}
                        className="p-1 hover:text-primary transition-colors"
                        title="Pan Left"
                      >
                        <ArrowLeft className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePan(0, 10)}
                        className="p-1 hover:text-primary transition-colors"
                        title="Tilt Up"
                      >
                        <ArrowUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePan(0, -10)}
                        className="p-1 hover:text-primary transition-colors"
                        title="Tilt Down"
                      >
                        <ArrowDown className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePan(-12, 0)}
                        className="p-1 hover:text-primary transition-colors"
                        title="Pan Right"
                      >
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setZoom(1);
                          setPan({ x: 0, y: 0 });
                        }}
                        className="p-1 hover:text-primary transition-colors"
                        title="Reset PTZ"
                      >
                        <RotateCcw className="w-3 h-3" />
                      </button>
                    </div>

                    <button
                      type="button"
                      onClick={() =>
                        showToastMsg(`Snapshot captured from ${selectedCam.id} (${selectedCam.coords}).`)
                      }
                      className="flex items-center gap-1 px-space-sm py-1 rounded-lg bg-surface-container hover:bg-surface-container-high text-on-surface font-telemetry-sm text-telemetry-sm transition-colors"
                    >
                      <Camera className="w-3.5 h-3.5 text-primary" />
                      <span>Snapshot</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setIsFullscreen((f) => !f)}
                      className="p-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high text-on-surface transition-colors"
                      title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen Feed'}
                    >
                      {isFullscreen ? (
                        <Minimize2 className="w-4 h-4" />
                      ) : (
                        <Maximize2 className="w-4 h-4" />
                      )}
                    </button>
                  </div>
                </div>
              </div>

              {/* Multi-Camera Thumbnail Strip Carousel */}
              <div className="flex flex-col gap-space-xs mt-space-xs">
                <div className="flex items-center justify-between px-space-xs">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                    Synchronized Intersection Feeds (Node Cluster BBSR-01)
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                    {stripCameras.length} of 184 Feeds Showing
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-space-sm">
                  {stripCameras.map((cam) => {
                    const isDegraded = cam.status === 'degraded';
                    return (
                      <div
                        key={cam.id}
                        onClick={() => handleSelectCamera(cam.id)}
                        className="group relative rounded-xl overflow-hidden bg-surface-container-low p-space-sm cursor-pointer hover:bg-surface-container transition-all shadow-md"
                      >
                        <div className="relative w-full aspect-video rounded-lg overflow-hidden mb-space-xs bg-surface-container-lowest">
                          <div
                            className="bg-cover bg-center w-full h-full opacity-60 group-hover:opacity-85 transition-opacity"
                            style={{ backgroundImage: `url('${cam.heroImageUrl}')` }}
                          />
                          <span className="absolute top-1 left-1.5 flex h-2 w-2">
                            {!isDegraded && (
                              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75" />
                            )}
                            <span
                              className={`relative inline-flex rounded-full h-2 w-2 ${
                                isDegraded ? 'bg-tertiary' : 'bg-secondary'
                              }`}
                            />
                          </span>
                          <span className="absolute bottom-1 right-1 px-1 rounded bg-surface-container-lowest/80 font-telemetry-sm text-telemetry-sm text-on-surface">
                            {cam.fps} FPS
                          </span>
                        </div>
                        <div className="flex flex-col">
                          <span className="font-title-sm text-title-sm text-on-surface truncate">
                            {cam.shortId}: {cam.shortName}
                          </span>
                          <div className="flex items-center justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant mt-0.5">
                            <span>{cam.vehPerMin} veh/min</span>
                            <span
                              className={`font-bold ${
                                isDegraded ? 'text-tertiary' : 'text-secondary'
                              }`}
                            >
                              {cam.statusLabel}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })}

                  {/* Add Node Slot */}
                  <button
                    type="button"
                    onClick={() => setShowAddModal(true)}
                    className="rounded-xl bg-surface-container-low/50 hover:bg-surface-container-low p-space-sm flex flex-col items-center justify-center text-center cursor-pointer transition-colors shadow-sm min-h-[140px]"
                  >
                    <div className="w-10 h-10 rounded-full bg-surface-container flex items-center justify-center text-primary mb-space-xs">
                      <PlusCircle className="w-5 h-5" />
                    </div>
                    <span className="font-title-sm text-title-sm text-on-surface">
                      Add Live Stream
                    </span>
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant mt-0.5">
                      184 Nodes Accessible
                    </span>
                  </button>
                </div>
              </div>
            </>
          ) : (
            /* Grid 2x2 or 3x3 Matrix View */
            <div
              className={`grid gap-space-md ${
                viewMode === 'grid-2x2'
                  ? 'grid-cols-1 md:grid-cols-2'
                  : 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'
              }`}
            >
              {onlineCameras
                .slice(0, viewMode === 'grid-2x2' ? 4 : 6)
                .map((cam) => {
                  const isActive = cam.id === selectedCam.id;
                  return (
                    <div
                      key={cam.id}
                      onClick={() => {
                        handleSelectCamera(cam.id);
                        setViewMode('hero-strip');
                      }}
                      className={`rounded-xl bg-surface-container-low/85 backdrop-blur-xl p-space-sm cursor-pointer transition-all shadow-lg hover:bg-surface-container ${
                        isActive ? 'ring-2 ring-primary' : ''
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-telemetry-sm text-telemetry-sm text-primary font-bold">
                          {cam.id}
                        </span>
                        <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                          {cam.fps} FPS • {cam.vehPerMin} veh/min
                        </span>
                      </div>
                      <div className="relative aspect-video rounded-lg overflow-hidden bg-surface-container-lowest mb-2">
                        <img
                          src={cam.heroImageUrl}
                          alt={cam.name}
                          className="w-full h-full object-cover opacity-80"
                        />
                        <div className="absolute bottom-2 left-2 px-1.5 py-0.5 rounded bg-surface-container-lowest/90 font-telemetry-sm text-[10px] text-primary">
                          YOLOv8 • {cam.inferenceMs}ms
                        </div>
                      </div>
                      <div className="font-title-sm text-title-sm text-on-surface truncate">
                        {cam.name}
                      </div>
                      <div className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                        {cam.corridor}
                      </div>
                    </div>
                  );
                })}
            </div>
          )}
        </div>

        {/* RIGHT INTELLIGENCE & ANALYTICS SIDEBAR (Col 4 of 12) */}
        <div className="xl:col-span-4 flex flex-col gap-space-md">
          {/* CARD 1: Real-Time Flow & Occupancy Index */}
          <div className="rounded-2xl bg-surface-container-low/85 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <Gauge className="w-5 h-5 text-primary" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Junction Dynamics
                </span>
              </div>
              <span className="px-space-xs py-0.5 rounded bg-surface-container font-telemetry-sm text-telemetry-sm text-secondary">
                LIVE 5-SEC REFRESH
              </span>
            </div>

            <div className="grid grid-cols-2 gap-space-sm items-center">
              {/* Circular Flow Gauge SVG */}
              <div className="relative flex flex-col items-center justify-center p-space-xs">
                <div className="relative w-32 h-32">
                  <svg className="w-32 h-32 -rotate-90 transform" viewBox="0 0 120 120">
                    <defs>
                      <linearGradient id="flowGradient" x1="0%" x2="100%" y1="0%" y2="100%">
                        <stop offset="0%" stopColor="#4cd7f5" />
                        <stop offset="60%" stopColor="#ffb955" />
                        <stop offset="100%" stopColor="#e5980f" />
                      </linearGradient>
                    </defs>
                    <circle
                      className="text-surface-container"
                      cx="60"
                      cy="60"
                      fill="none"
                      r="50"
                      stroke="currentColor"
                      strokeWidth="10"
                    />
                    <circle
                      className="transition-all duration-700"
                      cx="60"
                      cy="60"
                      fill="none"
                      r="50"
                      stroke="url(#flowGradient)"
                      strokeDasharray={circumference}
                      strokeDashoffset={dashOffset}
                      strokeLinecap="round"
                      strokeWidth="10"
                    />
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                    <span className="font-telemetry-lg text-telemetry-lg text-on-surface leading-none">
                      {liveOccupancy}%
                    </span>
                    <span className="font-badge-label text-badge-label text-tertiary uppercase mt-1">
                      {selectedCam.occupancyLabel}
                    </span>
                  </div>
                </div>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant mt-2 text-center">
                  Road Occupancy Index
                </span>
              </div>

              {/* Velocity & Volume Telemetry Matrix */}
              <div className="flex flex-col gap-space-sm">
                <div className="p-space-xs rounded-xl bg-surface-container flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Flow Rate
                  </span>
                  <span className="font-telemetry-md text-telemetry-md text-primary font-bold">
                    {liveFlowRate.toLocaleString()}{' '}
                    <span className="text-xs font-normal text-on-surface-variant">veh/hr</span>
                  </span>
                </div>
                <div className="p-space-xs rounded-xl bg-surface-container flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Ingress Velocity
                  </span>
                  <span className="font-telemetry-md text-telemetry-md text-secondary font-bold">
                    {selectedCam.ingressVelocity}{' '}
                    <span className="text-xs font-normal text-on-surface-variant">km/h avg</span>
                  </span>
                </div>
                <div className="p-space-xs rounded-xl bg-surface-container flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Egress Velocity
                  </span>
                  <span className="font-telemetry-md text-telemetry-md text-tertiary font-bold">
                    {selectedCam.egressVelocity}{' '}
                    <span className="text-xs font-normal text-on-surface-variant">km/h avg</span>
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* CARD 2: Live YOLOv8 Vehicle Classification Breakdown */}
          <div className="rounded-2xl bg-surface-container-low/85 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <PieChartIcon className="w-5 h-5 text-primary" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Vehicle Classification
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary font-bold">
                {selectedCam.classification.totalPerHr.toLocaleString()} Veh / Hr
              </span>
            </div>

            <div className="flex flex-col gap-space-sm">
              {/* Cars */}
              <div className="flex flex-col gap-1">
                <div className="flex items-center justify-between font-title-sm text-title-sm">
                  <span className="flex items-center gap-1.5 text-on-surface">
                    <span className="w-2.5 h-2.5 rounded-full bg-primary" />
                    Cars &amp; Taxis
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-primary font-bold">
                    {selectedCam.classification.cars.count}{' '}
                    <span className="text-on-surface-variant font-normal">
                      ({selectedCam.classification.cars.pct}%)
                    </span>
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-surface-container overflow-hidden">
                  <div
                    className="h-full bg-primary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.classification.cars.pct}%` }}
                  />
                </div>
              </div>

              {/* Two-Wheelers */}
              <div className="flex flex-col gap-1">
                <div className="flex items-center justify-between font-title-sm text-title-sm">
                  <span className="flex items-center gap-1.5 text-on-surface">
                    <span className="w-2.5 h-2.5 rounded-full bg-secondary" />
                    Two-Wheelers (M/C &amp; Scooters)
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary font-bold">
                    {selectedCam.classification.twoWheelers.count}{' '}
                    <span className="text-on-surface-variant font-normal">
                      ({selectedCam.classification.twoWheelers.pct}%)
                    </span>
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-surface-container overflow-hidden">
                  <div
                    className="h-full bg-secondary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.classification.twoWheelers.pct}%` }}
                  />
                </div>
                <div className="flex items-center justify-between px-space-xs mt-0.5">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    AI Helmet Detection
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary-fixed font-bold">
                    {selectedCam.classification.twoWheelers.helmetCompliance}
                  </span>
                </div>
              </div>

              {/* Public Transit */}
              <div className="flex flex-col gap-1">
                <div className="flex items-center justify-between font-title-sm text-title-sm">
                  <span className="flex items-center gap-1.5 text-on-surface">
                    <span className="w-2.5 h-2.5 rounded-full bg-tertiary" />
                    Public Transit (Mo Bus)
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-tertiary font-bold">
                    {selectedCam.classification.moBus.count}{' '}
                    <span className="text-on-surface-variant font-normal">
                      ({selectedCam.classification.moBus.pct}%)
                    </span>
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-surface-container overflow-hidden">
                  <div
                    className="h-full bg-tertiary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.classification.moBus.pct}%` }}
                  />
                </div>
              </div>

              {/* Heavy Commercial */}
              <div className="flex flex-col gap-1">
                <div className="flex items-center justify-between font-title-sm text-title-sm">
                  <span className="flex items-center gap-1.5 text-on-surface">
                    <span className="w-2.5 h-2.5 rounded-full bg-primary-fixed" />
                    Commercial Heavy Vehicles
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-primary-fixed font-bold">
                    {selectedCam.classification.heavy.count}{' '}
                    <span className="text-on-surface-variant font-normal">
                      ({selectedCam.classification.heavy.pct}%)
                    </span>
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-surface-container overflow-hidden">
                  <div
                    className="h-full bg-primary-fixed rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.classification.heavy.pct}%` }}
                  />
                </div>
              </div>
            </div>

            <div className="p-space-xs rounded-xl bg-surface-container-high/60 flex items-center justify-between text-body-sm">
              <span className="text-on-surface-variant">Delta vs. Baseline:</span>
              <span className="text-secondary font-telemetry-sm text-telemetry-sm font-bold">
                {selectedCam.classification.deltaText}
              </span>
            </div>
          </div>

          {/* CARD 3: Anomaly & Violation Live Stream */}
          <div className="rounded-2xl bg-surface-container-low/85 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <AlertTriangle className="w-5 h-5 text-error" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Active Edge Anomalies
                </span>
              </div>
              <span className="px-space-xs py-0.5 rounded-full bg-error-container text-on-error-container font-telemetry-sm text-telemetry-sm font-bold">
                {ACTIVE_EDGE_ANOMALIES.length} Flagged
              </span>
            </div>
            <div className="flex flex-col gap-space-xs">
              {ACTIVE_EDGE_ANOMALIES.map((anom) => {
                const colorClass =
                  anom.severity === 'error'
                    ? 'text-error'
                    : anom.severity === 'tertiary'
                    ? 'text-tertiary'
                    : 'text-primary';
                return (
                  <div
                    key={anom.id}
                    onClick={() => showToastMsg(`Anomaly ${anom.id} (${anom.title}) flagged for operator log.`)}
                    className="p-space-xs rounded-xl bg-surface-container/70 hover:bg-surface-container flex items-start gap-space-sm transition-colors cursor-pointer"
                  >
                    <AlertTriangle className={`w-4 h-4 mt-0.5 shrink-0 ${colorClass}`} />
                    <div className="flex flex-col flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <span className={`font-telemetry-sm text-telemetry-sm font-bold ${colorClass}`}>
                          {anom.id} • {anom.title}
                        </span>
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          {anom.time}
                        </span>
                      </div>
                      <p className="font-body-sm text-body-sm text-on-surface-variant truncate">
                        {anom.description}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* CARD 4: Edge Processing Pipeline Telemetry */}
          <div className="rounded-2xl bg-surface-container-low/85 backdrop-blur-xl p-space-md shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <Cpu className="w-5 h-5 text-secondary" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Edge Cluster Telemetry
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                Jetson Orin 64GB
              </span>
            </div>
            <div className="grid grid-cols-3 gap-space-xs text-center min-w-0 [&>*]:min-w-0 [&>*]:break-words">
              <div className="p-space-xs rounded-xl bg-surface-container flex flex-col items-center">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  CPU LOAD
                </span>
                <span className="font-telemetry-md text-telemetry-md text-on-surface font-bold">
                  {selectedCam.clusterTelemetry.cpu}%
                </span>
                <div className="w-full h-1 bg-surface-container-high rounded-full mt-1">
                  <div
                    className="h-full bg-secondary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.clusterTelemetry.cpu}%` }}
                  />
                </div>
              </div>
              <div className="p-space-xs rounded-xl bg-surface-container flex flex-col items-center">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  GPU LOAD
                </span>
                <span className="font-telemetry-md text-telemetry-md text-primary font-bold">
                  {selectedCam.clusterTelemetry.gpu}%
                </span>
                <div className="w-full h-1 bg-surface-container-high rounded-full mt-1">
                  <div
                    className="h-full bg-primary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.clusterTelemetry.gpu}%` }}
                  />
                </div>
              </div>
              <div className="p-space-xs rounded-xl bg-surface-container flex flex-col items-center">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  NPU ENGINE
                </span>
                <span className="font-telemetry-md text-telemetry-md text-tertiary font-bold">
                  {selectedCam.clusterTelemetry.npu}%
                </span>
                <div className="w-full h-1 bg-surface-container-high rounded-full mt-1">
                  <div
                    className="h-full bg-tertiary rounded-full transition-all duration-500"
                    style={{ width: `${selectedCam.clusterTelemetry.npu}%` }}
                  />
                </div>
              </div>
            </div>
            <div className="flex items-center justify-between font-telemetry-sm text-telemetry-sm px-space-xs pt-1 text-on-surface-variant">
              <span>YOLOv8x-Custom-Odisha-INT8</span>
              <span className="text-secondary flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-secondary" />
                Zero-Loss Tracking
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Add Live Stream Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-surface-container-lowest/80 backdrop-blur-md p-4">
          <div className="w-full max-w-md rounded-2xl bg-surface-container p-space-lg shadow-2xl border border-outline-variant/40 flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <h3 className="font-headline-md text-headline-md text-on-surface font-bold">
                Select Edge Camera Node
              </h3>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="p-1 rounded-lg bg-surface-container-high text-on-surface-variant hover:text-on-surface"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex flex-col gap-2">
              {onlineCameras.map((cam) => (
                <button
                  key={cam.id}
                  type="button"
                  onClick={() => {
                    handleSelectCamera(cam.id);
                    setShowAddModal(false);
                    showToastMsg(`Switched Hero Feed to ${cam.id} (${cam.shortName}).`);
                  }}
                  className="p-3 rounded-xl bg-surface-container-low hover:bg-surface-container-high text-left flex items-center justify-between transition-colors"
                >
                  <div>
                    <div className="font-telemetry-sm text-telemetry-sm text-primary font-bold">
                      {cam.id}
                    </div>
                    <div className="font-title-sm text-title-sm text-on-surface">
                      {cam.name}
                    </div>
                  </div>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                    {cam.fps} FPS
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
