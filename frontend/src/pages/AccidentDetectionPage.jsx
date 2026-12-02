import React, { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Ban,
  Camera,
  Check,
  CheckCircle2,
  Eye,
  History,
  Info,
  MapPin,
  Maximize2,
  Navigation,
  Pause,
  Play,
  Radio,
  Send,
  ShieldAlert,
  SkipBack,
  SkipForward,
  Snowflake,
  X,
  XCircle,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import IncidentModal from '../components/IncidentModal';
import { INCIDENT_CANDIDATES, INITIAL_AUDIT_LOG } from '../data/mockOpsData';

const REJECT_REASONS = [
  { id: 'slowdown', label: 'Normal Sudden Slowdown / Queue Congestion' },
  { id: 'glare', label: 'Optical Camera Glare / Lens Reflection Anomaly' },
  { id: 'nearmiss', label: 'Near-Miss Collision (Vehicles Resumed Normal Speed)' },
];

export default function AccidentDetectionPage() {
  const [incidents, setIncidents] = useState(INCIDENT_CANDIDATES);
  const [selectedId, setSelectedId] = useState(INCIDENT_CANDIDATES[0].id);
  const [auditLog, setAuditLog] = useState(INITIAL_AUDIT_LOG);

  // Video telemetry controls state
  const [isPlaying, setIsPlaying] = useState(true);
  const [isFrozen, setIsFrozen] = useState(false);
  const [isSlowMo, setIsSlowMo] = useState(false);
  const [scrubberPct, setScrubberPct] = useState(75);

  // Modals & toast state
  const [detailsModalOpen, setDetailsModalOpen] = useState(false);
  const [verifyModalOpen, setVerifyModalOpen] = useState(false);
  const [rejectModalOpen, setRejectModalOpen] = useState(false);
  const [rejectReason, setRejectReason] = useState('slowdown');
  const [rejectNote, setRejectNote] = useState('');
  const [toast, setToast] = useState(null);

  const selectedIncident = useMemo(
    () => incidents.find((inc) => inc.id === selectedId) || incidents[0],
    [incidents, selectedId]
  );

  const pendingCount = useMemo(
    () => incidents.filter((inc) => inc.status === 'pending').length,
    [incidents]
  );

  const showToast = (title, message, isError = false) => {
    setToast({ title, message, isError });
    setTimeout(() => setToast(null), 4000);
  };

  const formatNowIst = () => {
    const now = new Date();
    return `${now.toLocaleTimeString('en-GB', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    })} IST`;
  };

  const handleVerifyIncident = (targetId = selectedIncident.id) => {
    const target = incidents.find((i) => i.id === targetId);
    if (!target || target.status === 'verified') return;

    setIncidents((prev) =>
      prev.map((inc) => (inc.id === targetId ? { ...inc, status: 'verified' } : inc))
    );
    setAuditLog((prev) => [
      {
        id: target.id,
        location: target.location.split(',')[0],
        detail: `Verified • ${target.dispatchSummary}`,
        operator: 'Rajesh S. (Chief)',
        time: formatNowIst(),
        status: 'verified',
      },
      ...prev,
    ]);
    setVerifyModalOpen(false);
    setDetailsModalOpen(false);
    showToast('Emergency Units Alerted', target.dispatchSummary, false);
  };

  const handleRejectIncident = (targetId = selectedIncident.id, reasonText) => {
    const target = incidents.find((i) => i.id === targetId);
    if (!target || target.status === 'rejected') return;

    const chosenReason =
      reasonText ||
      REJECT_REASONS.find((r) => r.id === rejectReason)?.label ||
      'Operator marked false positive';
    const noteSuffix = rejectNote.trim() ? ` (${rejectNote.trim()})` : '';

    setIncidents((prev) =>
      prev.map((inc) => (inc.id === targetId ? { ...inc, status: 'rejected' } : inc))
    );
    setAuditLog((prev) => [
      {
        id: target.id,
        location: target.location.split(',')[0],
        detail: `Rejected: ${chosenReason}${noteSuffix}`,
        operator: 'Rajesh S. (Chief)',
        time: formatNowIst(),
        status: 'rejected',
      },
      ...prev,
    ]);
    setRejectModalOpen(false);
    setDetailsModalOpen(false);
    setRejectNote('');
    showToast(
      'Candidate Marked False Positive',
      'Logged to telemetry ML database for sensor recalibration.',
      true
    );
  };

  const handleTogglePlay = () => {
    setIsPlaying((prev) => {
      const next = !prev;
      if (next && isFrozen) setIsFrozen(false);
      return next;
    });
  };

  const handleToggleFreeze = () => {
    setIsFrozen((prev) => {
      const next = !prev;
      setIsPlaying(!next);
      return next;
    });
  };

  const modalIncidentPayload = useMemo(
    () => ({
      id: selectedIncident.id,
      title: `Incident #${selectedIncident.id}`,
      severity: selectedIncident.severity.includes('HIGH')
        ? 'HIGH'
        : selectedIncident.severity.includes('MEDIUM')
        ? 'MEDIUM'
        : 'LOW',
      status: selectedIncident.status,
      cameraId: selectedIncident.cameraId,
      confidence: selectedIncident.confidence,
      detectionType: selectedIncident.classification,
      vehiclesInvolved: `${selectedIncident.vehicleTypes} • ${selectedIncident.lanesObstructed}`,
      timestamp: selectedIncident.timestamp,
      location: selectedIncident.location,
      description: `${selectedIncident.corridor}. Peak impact ${selectedIncident.impactPeakG}g with ${selectedIncident.debrisRadiusM}m debris radius and projected +${selectedIncident.delayProjectionMin}m corridor delay.`,
    }),
    [selectedIncident]
  );

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {/* Top Operational Banner & Protocol Advisory */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-space-sm p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl mb-space-md shadow-xl">
        <div className="flex items-start lg:items-center gap-space-md">
          <div className="p-space-xs rounded-lg bg-error/15 text-error flex items-center justify-center">
            <ShieldAlert className="w-7 h-7 animate-pulse" />
          </div>
          <div className="flex flex-col">
            <div className="flex items-center gap-space-xs flex-wrap">
              <span className="font-headline-md text-headline-md text-on-surface">
                Emergency Accident Candidate Triage &amp; Verification Desk
              </span>
              <span className="px-space-xs py-0.5 rounded bg-surface-container-high font-telemetry-sm text-telemetry-sm text-secondary">
                {selectedIncident.zone}
              </span>
              <span className="px-space-xs py-0.5 rounded bg-error-container/60 font-telemetry-sm text-telemetry-sm text-error">
                {pendingCount} Pending Queue
              </span>
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant flex items-center gap-space-xs mt-0.5">
              <MapPin className="w-3.5 h-3.5 text-primary" />
              Location: {selectedIncident.corridor}
            </span>
          </div>
        </div>

        {/* Clear Demo Disclaimer Pill */}
        <div className="flex items-center gap-space-sm px-space-md py-space-xs rounded-lg bg-surface-container-highest/80 backdrop-blur-md">
          <AlertTriangle className="w-4 h-4 text-tertiary shrink-0" />
          <p className="font-telemetry-sm text-telemetry-sm text-tertiary max-w-xl">
            <span className="font-bold uppercase tracking-wider text-on-surface">Demo Notice:</span>{' '}
            AI-Generated Accident Candidate. Human Verification Required Before Any Emergency Action
            or Dispatch Simulation.
          </p>
        </div>
      </div>

      {/* Incident Candidate Queue Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-space-sm mb-space-md">
        {incidents.map((inc) => {
          const isSelected = inc.id === selectedIncident.id;
          const statusStyle =
            inc.status === 'verified'
              ? 'bg-secondary-container/30 text-secondary'
              : inc.status === 'rejected'
              ? 'bg-surface-container-highest text-on-surface-variant'
              : 'bg-error-container/60 text-error';

          return (
            <div
              key={inc.id}
              onClick={() => setSelectedId(inc.id)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') setSelectedId(inc.id);
              }}
              className={`p-space-sm rounded-xl backdrop-blur-xl transition-all cursor-pointer flex items-center justify-between gap-2 ${
                isSelected
                  ? 'bg-surface-container-high ring-2 ring-primary shadow-lg'
                  : 'bg-surface-container/60 hover:bg-surface-container-high/80'
              }`}
            >
              <div className="flex flex-col min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-telemetry-sm text-telemetry-sm font-bold text-primary">
                    #{inc.id}
                  </span>
                  <span
                    className={`px-1.5 py-0.5 rounded font-badge-label text-badge-label uppercase ${statusStyle}`}
                  >
                    {inc.status}
                  </span>
                </div>
                <span className="font-title-sm text-title-sm text-on-surface truncate mt-0.5">
                  {inc.classification}
                </span>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant truncate">
                  {inc.cameraId} • {inc.confidence}% conf
                </span>
              </div>

              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setSelectedId(inc.id);
                  setDetailsModalOpen(true);
                }}
                title="Open Incident Details Modal"
                className="shrink-0 p-2 rounded-lg bg-surface-container-lowest/70 hover:bg-primary hover:text-on-primary text-on-surface-variant transition-colors"
              >
                <Eye className="w-4 h-4" />
              </button>
            </div>
          );
        })}
      </div>

      {/* Main Split Layout (60% / 40%) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-space-md w-full">
        {/* LEFT COLUMN: Live Evidence & Vision Telemetry */}
        <div className="xl:col-span-7 flex flex-col gap-space-md min-w-0">
          {/* Video Surveillance Shell */}
          <div className="relative rounded-xl overflow-hidden bg-surface-container-lowest shadow-2xl flex flex-col">
            {/* Feed Top Metadata Ribbon */}
            <div className="flex items-center justify-between px-space-md py-space-xs bg-surface-container-low/90 backdrop-blur-md z-20 flex-wrap gap-2">
              <div className="flex items-center gap-space-xs">
                <span className="h-2.5 w-2.5 rounded-full bg-error animate-ping" />
                <span className="font-telemetry-sm text-telemetry-sm text-error uppercase font-bold tracking-wider">
                  LIVE RTSP STREAM
                </span>
                <span className="text-on-surface-variant font-telemetry-sm text-telemetry-sm">|</span>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface font-semibold">
                  {selectedIncident.cameraId}: {selectedIncident.cameraName}
                </span>
              </div>
              <div className="flex items-center gap-space-sm font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                <span className="hidden sm:inline-block px-2 py-0.5 rounded bg-surface-container font-mono text-primary">
                  REC • {selectedIncident.hardware.recTime}
                </span>
                <span className="flex items-center gap-1 text-secondary">
                  <Radio className="w-3.5 h-3.5" /> {selectedIncident.hardware.bitrate}
                </span>
              </div>
            </div>

            {/* Video Player Display with Simulated Overlays */}
            <div className="relative w-full h-[410px] bg-surface-dim overflow-hidden select-none group">
              <img
                className="w-full h-full object-cover opacity-85 brightness-95 contrast-125"
                alt={`Surveillance capture at ${selectedIncident.location}`}
                src={selectedIncident.snapshotUrl}
              />
              <div className="absolute inset-0 pointer-events-none bg-gradient-to-t from-surface-container-lowest/90 via-transparent to-surface-container-lowest/30" />

              {/* CV Bounding Box 1: Collided Vehicle */}
              <div className="absolute top-[28%] left-[24%] w-[38%] h-[34%] pointer-events-none transition-transform duration-300">
                <div className="w-full h-full rounded bg-error-container/20 shadow-[0_0_15px_rgba(239,68,68,0.45)] relative">
                  <div className="absolute -top-7 left-0 px-2 py-0.5 rounded bg-error text-on-error font-telemetry-sm text-telemetry-sm flex items-center gap-1.5 shadow-md whitespace-nowrap">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>ID #TK-4821 [Impact Velocity {selectedIncident.deltaVelocity}]</span>
                  </div>
                  <span className="absolute -top-1 -left-1 w-3 h-3 bg-error" />
                  <span className="absolute -top-1 -right-1 w-3 h-3 bg-error" />
                  <span className="absolute -bottom-1 -left-1 w-3 h-3 bg-error" />
                  <span className="absolute -bottom-1 -right-1 w-3 h-3 bg-error" />
                  <div className="absolute bottom-1 right-2 text-right">
                    <span className="px-1.5 py-0.5 rounded bg-surface-container-lowest/90 text-error font-telemetry-sm text-telemetry-sm">
                      COLLISION ANGLE: 41°
                    </span>
                  </div>
                </div>
              </div>

              {/* CV Bounding Box 2: Secondary Vehicle */}
              <div className="absolute top-[62%] left-[44%] w-[22%] h-[24%] pointer-events-none">
                <div className="w-full h-full rounded bg-tertiary-container/25 shadow-[0_0_12px_rgba(245,166,35,0.4)] relative">
                  <div className="absolute -top-7 left-0 px-2 py-0.5 rounded bg-tertiary text-on-tertiary font-telemetry-sm text-telemetry-sm flex items-center gap-1 shadow-md whitespace-nowrap">
                    <span>ID #MC-1092 [Static Tilt &gt; 75°]</span>
                  </div>
                  <span className="absolute -top-1 -left-1 w-2.5 h-2.5 bg-tertiary" />
                  <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-tertiary" />
                  <span className="absolute -bottom-1 -left-1 w-2.5 h-2.5 bg-tertiary" />
                  <span className="absolute -bottom-1 -right-1 w-2.5 h-2.5 bg-tertiary" />
                </div>
              </div>

              {/* CV Bounding Box 3: Trailing Vehicle */}
              <div className="hidden sm:block absolute top-[16%] left-[64%] w-[28%] h-[32%] pointer-events-none">
                <div className="w-full h-full rounded bg-tertiary-fixed/15 shadow-[0_0_10px_rgba(255,221,180,0.3)] relative">
                  <div className="absolute -top-6 left-0 px-2 py-0.5 rounded bg-tertiary-fixed text-on-tertiary-fixed font-telemetry-sm text-telemetry-sm flex items-center gap-1 whitespace-nowrap shadow-sm">
                    <span>ID #SUV-9012 [Braking 1.2m]</span>
                  </div>
                  <span className="absolute -top-1 -left-1 w-2 h-2 bg-tertiary-fixed" />
                  <span className="absolute -top-1 -right-1 w-2 h-2 bg-tertiary-fixed" />
                  <span className="absolute -bottom-1 -left-1 w-2 h-2 bg-tertiary-fixed" />
                  <span className="absolute -bottom-1 -right-1 w-2 h-2 bg-tertiary-fixed" />
                </div>
              </div>

              {/* HUD Floating Badge: Detection Confidence */}
              <div className="absolute top-3 right-3 px-space-sm py-1.5 rounded-lg bg-surface-container-high/90 backdrop-blur-md shadow-lg flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-primary" />
                <div className="flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-primary font-bold">
                    {selectedIncident.confidence}% Confidence
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    {selectedIncident.modelName}
                  </span>
                </div>
              </div>

              {/* Watermark / Coordinates HUD */}
              <div className="absolute bottom-3 left-3 px-space-sm py-1 rounded bg-surface-container-lowest/80 backdrop-blur-md font-telemetry-sm text-telemetry-sm text-on-surface-variant flex items-center gap-3 flex-wrap">
                <span>{selectedIncident.fov}</span>
                <span>•</span>
                <span>GPS: {selectedIncident.gps}</span>
                <span>•</span>
                <span className="text-secondary">ELEV: {selectedIncident.elev}</span>
              </div>

              {/* Freeze Frame Indicator Pill */}
              {isFrozen && (
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 px-space-md py-space-xs rounded-full bg-error text-on-error font-headline-md text-headline-md flex items-center gap-space-xs shadow-2xl animate-pulse">
                  <Pause className="w-5 h-5" />
                  <span>EVENT IMPACT FREEZE: FRAME #2481</span>
                </div>
              )}
            </div>

            {/* Video Controls & Temporal Scrubber Bar */}
            <div className="p-space-sm bg-surface-container-high/95 backdrop-blur-lg flex flex-col gap-space-xs">
              <div className="flex items-center gap-space-sm">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant w-14">
                  14:27:45
                </span>
                <div
                  onClick={(e) => {
                    const rect = e.currentTarget.getBoundingClientRect();
                    const pct = Math.min(100, Math.max(5, Math.round(((e.clientX - rect.left) / rect.width) * 100)));
                    setScrubberPct(pct);
                  }}
                  className="relative flex-1 h-3 bg-surface-container rounded-full cursor-pointer flex items-center"
                >
                  <div
                    className="h-full bg-primary-container rounded-full relative transition-all"
                    style={{ width: `${scrubberPct}%` }}
                  >
                    <div className="absolute right-0 top-1/2 -translate-y-1/2 w-4 h-4 rounded-full bg-error shadow-[0_0_8px_rgba(239,68,68,0.9)] flex items-center justify-center">
                      <div className="w-1.5 h-1.5 bg-surface-container-lowest rounded-full" />
                    </div>
                  </div>
                  <span className="absolute left-3/4 -top-6 -translate-x-1/2 font-telemetry-sm text-telemetry-sm text-error bg-surface-container-lowest px-1.5 py-0.5 rounded shadow">
                    IMPACT {selectedIncident.impactTimestamp}
                  </span>
                </div>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant w-14 text-right">
                  14:28:30
                </span>
              </div>

              <div className="flex items-center justify-between pt-1 flex-wrap gap-2">
                <div className="flex items-center gap-space-xs">
                  <button
                    type="button"
                    onClick={handleTogglePlay}
                    className="p-space-xs rounded bg-surface-container hover:bg-surface-container-highest text-primary transition-colors flex items-center justify-center"
                  >
                    {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => setIsSlowMo((s) => !s)}
                    className={`px-space-xs py-1 rounded font-telemetry-sm text-telemetry-sm transition-colors ${
                      isSlowMo
                        ? 'bg-primary-container text-on-primary-container font-semibold'
                        : 'bg-surface-container hover:bg-surface-container-highest text-on-surface'
                    }`}
                  >
                    {isSlowMo ? '1.0x Normal Speed' : '0.5x Slow-Mo'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setScrubberPct((p) => Math.max(5, p - 5))}
                    className="p-space-xs rounded bg-surface-container hover:bg-surface-container-highest text-on-surface-variant hover:text-on-surface transition-colors"
                  >
                    <SkipBack className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setScrubberPct((p) => Math.min(100, p + 5))}
                    className="p-space-xs rounded bg-surface-container hover:bg-surface-container-highest text-on-surface-variant hover:text-on-surface transition-colors"
                  >
                    <SkipForward className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={handleToggleFreeze}
                    className={`px-space-xs py-1 rounded font-telemetry-sm text-telemetry-sm transition-colors flex items-center gap-1 ${
                      isFrozen
                        ? 'bg-error text-on-error'
                        : 'bg-error/20 hover:bg-error/30 text-error'
                    }`}
                  >
                    <Snowflake className="w-3.5 h-3.5" />
                    <span>{isFrozen ? 'Unfreeze Frame' : 'Freeze Impact'}</span>
                  </button>
                </div>

                <div className="flex items-center gap-space-sm font-telemetry-sm text-telemetry-sm">
                  <span className="text-on-surface-variant">Preset:</span>
                  <span className="px-2 py-0.5 rounded bg-surface-container text-secondary font-semibold">
                    {selectedIncident.hardware.preset}
                  </span>
                  <button
                    type="button"
                    onClick={() => setDetailsModalOpen(true)}
                    title="Inspect Incident Modal"
                    className="p-1 rounded bg-surface-container text-on-surface-variant hover:text-on-surface"
                  >
                    <Maximize2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>

            {/* Camera Technical Hardware Specs Footer */}
            <div className="px-space-md py-space-xs bg-surface-container-lowest font-telemetry-sm text-telemetry-sm text-on-surface-variant flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 flex-wrap">
                <Camera className="w-3.5 h-3.5 text-primary" />
                <span className="text-on-surface">{selectedIncident.hardware.model}</span>
                <span>•</span>
                <span>Optical Zoom: {selectedIncident.hardware.zoom}</span>
                <span>•</span>
                <span>Resolution: {selectedIncident.hardware.resolution}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1 text-secondary">
                  <span className="h-1.5 w-1.5 rounded-full bg-secondary" /> IR Flood Active
                </span>
                <span>Stream ID: {selectedIncident.hardware.streamId}</span>
              </div>
            </div>
          </div>

          {/* Temporal Anomaly Deceleration Graph Panel (Recharts) */}
          <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div className="flex items-center gap-space-xs">
                <Activity className="w-4 h-4 text-error" />
                <span className="font-title-sm text-title-sm text-on-surface">
                  Temporal Anomaly Graph: Sudden Deceleration Spike
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-error bg-error/15 px-2 py-0.5 rounded font-bold">
                DELTA: {selectedIncident.deltaVelocity}
              </span>
            </div>

            <div className="relative w-full h-36 bg-surface-container-lowest/60 rounded-lg p-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={selectedIncident.decelerationSeries}
                  margin={{ top: 10, right: 16, left: -18, bottom: 0 }}
                >
                  <defs>
                    <linearGradient id="decelGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#4cd7f5" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#4cd7f5" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(188,201,205,0.12)" />
                  <XAxis
                    dataKey="t"
                    tick={{ fill: '#869397', fontSize: 10, fontFamily: 'JetBrains Mono' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fill: '#869397', fontSize: 10, fontFamily: 'JetBrains Mono' }}
                    axisLine={false}
                    tickLine={false}
                    unit=" km/h"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#16202f',
                      border: '1px solid rgba(255,180,171,0.35)',
                      borderRadius: '0.75rem',
                      fontFamily: 'JetBrains Mono',
                      fontSize: '11px',
                      color: '#d8e3f7',
                    }}
                  />
                  <ReferenceLine
                    x={selectedIncident.decelerationSeries.find((d) => d.isImpact)?.t}
                    stroke="#ffb4ab"
                    strokeDasharray="2 2"
                    strokeWidth={1.5}
                  />
                  <Area
                    type="monotone"
                    dataKey="velocity"
                    stroke="#4cd7f5"
                    strokeWidth={2.5}
                    fill="url(#decelGrad)"
                    name="Tracked Velocity (km/h)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <div className="flex items-center justify-between text-on-surface-variant font-telemetry-sm text-telemetry-sm">
              <span>Continuous Kinematic Trajectory (T-Minus 30s)</span>
              <span className="text-secondary flex items-center gap-1">
                <span className="h-1.5 w-1.5 rounded-full bg-secondary" /> Multi-Object Tracker
                Active
              </span>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN: Incident Candidate & Operator Protocol */}
        <div className="xl:col-span-5 flex flex-col gap-space-md min-w-0">
          {/* Incident Candidate Card */}
          <div className="p-space-lg rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-2xl flex flex-col gap-space-md">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div className="flex items-center gap-space-xs">
                {selectedIncident.status === 'pending' ? (
                  <span className="px-space-sm py-1 rounded-full bg-error-container text-on-error-container font-badge-label text-badge-label uppercase tracking-widest flex items-center gap-1.5 shadow-[0_0_12px_rgba(239,68,68,0.5)]">
                    <span className="h-2 w-2 rounded-full bg-error animate-ping" />
                    PENDING OPERATOR VERIFICATION
                  </span>
                ) : selectedIncident.status === 'verified' ? (
                  <span className="px-space-sm py-1 rounded-full bg-secondary-container text-on-secondary-container font-badge-label text-badge-label uppercase tracking-widest flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    VERIFIED &amp; DISPATCHED
                  </span>
                ) : (
                  <span className="px-space-sm py-1 rounded-full bg-surface-container-highest text-on-surface-variant font-badge-label text-badge-label uppercase tracking-widest flex items-center gap-1.5">
                    <Ban className="w-3.5 h-3.5" />
                    REJECTED FALSE POSITIVE
                  </span>
                )}
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                T-Elapsed: <strong className="text-tertiary">{selectedIncident.elapsed}</strong>
              </span>
            </div>

            <div className="flex flex-col gap-0.5">
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className="font-telemetry-lg text-telemetry-lg text-primary tracking-tight">
                  INCIDENT #{selectedIncident.id}
                </span>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  Time: {selectedIncident.timestamp}
                </span>
              </div>
              <p className="font-body-md text-body-md text-on-surface font-medium flex items-center gap-1.5">
                <Navigation className="w-4 h-4 text-error shrink-0" />
                {selectedIncident.location}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-space-sm">
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 backdrop-blur-sm flex flex-col gap-0.5">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                  Classification
                </span>
                <span className="font-title-sm text-title-sm text-on-surface">
                  {selectedIncident.classification}
                </span>
                <span className="font-body-sm text-body-sm text-secondary">
                  {selectedIncident.vehicleTypes}
                </span>
              </div>
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 backdrop-blur-sm flex flex-col gap-0.5">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                  Estimated Severity
                </span>
                <span className="font-title-sm text-title-sm text-error font-bold flex items-center gap-1">
                  <AlertTriangle className="w-4 h-4" /> {selectedIncident.severity}
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant">
                  {selectedIncident.lanesObstructed}
                </span>
              </div>
            </div>

            {/* AI Diagnostic Telemetry Trio */}
            <div className="flex flex-col gap-space-xs pt-1">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                AI Diagnostic Telemetry
              </span>
              <div className="grid grid-cols-3 gap-space-xs">
                <div className="p-space-xs px-space-sm rounded-lg bg-surface-container-lowest/80 text-center flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Impact Peak
                  </span>
                  <span className="font-telemetry-lg text-telemetry-lg text-error">
                    {selectedIncident.impactPeakG}
                    <span className="text-body-sm text-on-surface-variant">g</span>
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                    Sensor Verified
                  </span>
                </div>
                <div className="p-space-xs px-space-sm rounded-lg bg-surface-container-lowest/80 text-center flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Debris Radius
                  </span>
                  <span className="font-telemetry-lg text-telemetry-lg text-tertiary">
                    {selectedIncident.debrisRadiusM}
                    <span className="text-body-sm text-on-surface-variant">m</span>
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Flyover Edge
                  </span>
                </div>
                <div className="p-space-xs px-space-sm rounded-lg bg-surface-container-lowest/80 text-center flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Delay Projection
                  </span>
                  <span className="font-telemetry-lg text-telemetry-lg text-primary">
                    +{selectedIncident.delayProjectionMin}
                    <span className="text-body-sm text-on-surface-variant">m</span>
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-error">
                    Gridlock Risk
                  </span>
                </div>
              </div>
            </div>

            {/* SOP Verification Pipeline */}
            <div className="flex flex-col gap-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                SOP Verification Pipeline
              </span>
              <div className="flex items-center gap-space-xs">
                <div
                  className={`flex-1 p-space-xs px-2 rounded-lg flex items-center gap-1.5 shadow ${
                    selectedIncident.status === 'verified'
                      ? 'bg-secondary-container text-on-secondary-container'
                      : 'bg-primary-container text-on-primary-container'
                  }`}
                >
                  <span className="w-4 h-4 rounded-full bg-surface-container-lowest text-primary font-telemetry-sm text-telemetry-sm flex items-center justify-center font-bold">
                    1
                  </span>
                  <div className="flex flex-col">
                    <span className="font-title-sm text-title-sm leading-tight">Human Verify</span>
                    <span className="font-telemetry-sm text-telemetry-sm opacity-90">
                      {selectedIncident.status === 'pending' ? 'Current Step' : 'Completed'}
                    </span>
                  </div>
                </div>
                <ArrowRight className="w-3.5 h-3.5 text-outline shrink-0" />
                <div
                  className={`flex-1 p-space-xs px-2 rounded-lg flex items-center gap-1.5 ${
                    selectedIncident.status === 'verified'
                      ? 'bg-primary-container text-on-primary-container'
                      : 'bg-surface-container-high text-on-surface-variant'
                  }`}
                >
                  <span className="w-4 h-4 rounded-full bg-surface-container-highest text-on-surface font-telemetry-sm text-telemetry-sm flex items-center justify-center">
                    2
                  </span>
                  <div className="flex flex-col">
                    <span className="font-title-sm text-title-sm leading-tight text-on-surface">
                      108/112 CAD
                    </span>
                    <span className="font-telemetry-sm text-telemetry-sm">
                      {selectedIncident.status === 'verified' ? 'Transmitted' : 'Auto-Packaging'}
                    </span>
                  </div>
                </div>
                <ArrowRight className="w-3.5 h-3.5 text-outline shrink-0" />
                <div className="flex-1 p-space-xs px-2 rounded-lg bg-surface-container-high text-on-surface-variant flex items-center gap-1.5">
                  <span className="w-4 h-4 rounded-full bg-surface-container-highest text-on-surface font-telemetry-sm text-telemetry-sm flex items-center justify-center">
                    3
                  </span>
                  <div className="flex flex-col">
                    <span className="font-title-sm text-title-sm leading-tight text-on-surface">
                      Diversion
                    </span>
                    <span className="font-telemetry-sm text-telemetry-sm">Dynamic VMS</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Liquid Glass Action Triggers */}
            <div className="flex flex-col gap-space-sm pt-2">
              <button
                type="button"
                disabled={selectedIncident.status !== 'pending'}
                onClick={() => setVerifyModalOpen(true)}
                className={`w-full py-space-sm px-space-md rounded-xl font-headline-md text-headline-md tracking-wide transition-all flex items-center justify-center gap-space-sm ${
                  selectedIncident.status === 'verified'
                    ? 'bg-secondary text-on-secondary cursor-default'
                    : selectedIncident.status === 'rejected'
                    ? 'bg-surface-container-high text-on-surface-variant opacity-50 cursor-not-allowed'
                    : 'bg-error text-on-error shadow-[0_0_24px_rgba(239,68,68,0.45)] hover:shadow-[0_0_36px_rgba(239,68,68,0.65)] hover:brightness-110 active:scale-[0.99] cursor-pointer'
                }`}
              >
                <CheckCircle2 className="w-5 h-5" />
                <span>
                  {selectedIncident.status === 'verified'
                    ? 'DISPATCHED & CORRIDOR ACTIVATED'
                    : 'VERIFY INCIDENT & INITIATE PROTOCOL'}
                </span>
              </button>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-xs">
                <button
                  type="button"
                  disabled={selectedIncident.status !== 'pending'}
                  onClick={() => setRejectModalOpen(true)}
                  className={`py-space-sm px-space-md rounded-xl font-title-sm text-title-sm transition-all flex items-center justify-center gap-space-xs ${
                    selectedIncident.status === 'rejected'
                      ? 'bg-surface-container-highest text-on-surface cursor-default'
                      : selectedIncident.status === 'verified'
                      ? 'bg-surface-container-high text-on-surface-variant opacity-50 cursor-not-allowed'
                      : 'bg-surface-container-high hover:bg-surface-container-highest text-on-surface-variant hover:text-on-surface cursor-pointer'
                  }`}
                >
                  <XCircle className="w-4 h-4" />
                  <span>
                    {selectedIncident.status === 'rejected'
                      ? 'LOGGED FALSE POSITIVE'
                      : 'REJECT / FALSE POSITIVE'}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => setDetailsModalOpen(true)}
                  className="py-space-sm px-space-md rounded-xl bg-surface-container-high hover:bg-surface-bright text-primary font-title-sm text-title-sm transition-all flex items-center justify-center gap-space-xs cursor-pointer"
                >
                  <Eye className="w-4 h-4" />
                  <span>INSPECT MODAL DETAILS</span>
                </button>
              </div>
            </div>
          </div>

          {/* Recent Incident Audit Log */}
          <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-xl flex flex-col gap-space-sm flex-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <History className="w-4 h-4 text-primary" />
                <span className="font-title-sm text-title-sm text-on-surface">
                  Recent Incident Audit Log
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary uppercase">
                Today&apos;s Shift: {auditLog.length} Triage
              </span>
            </div>

            <div className="flex flex-col gap-space-xs max-h-72 overflow-y-auto pr-1">
              {auditLog.map((entry, idx) => (
                <div
                  key={`${entry.id}-${idx}`}
                  className="p-space-xs px-space-sm rounded-lg bg-surface-container-low/90 flex items-center justify-between hover:bg-surface-container-high/60 transition-colors gap-2"
                >
                  <div className="flex items-center gap-space-sm min-w-0">
                    {entry.status === 'verified' ? (
                      <CheckCircle2 className="w-4 h-4 text-error shrink-0" />
                    ) : entry.status === 'rejected' ? (
                      <Ban className="w-4 h-4 text-on-surface-variant shrink-0" />
                    ) : (
                      <Check className="w-4 h-4 text-secondary shrink-0" />
                    )}
                    <div className="flex flex-col min-w-0">
                      <span className="font-telemetry-sm text-telemetry-sm text-on-surface font-semibold truncate">
                        #{entry.id} • {entry.location}
                      </span>
                      <span className="font-body-sm text-body-sm text-on-surface-variant truncate">
                        {entry.detail}
                      </span>
                    </div>
                  </div>
                  <div className="text-right flex flex-col items-end shrink-0">
                    <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                      {entry.operator}
                    </span>
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      {entry.time}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Shared IncidentModal Details View */}
      <IncidentModal
        incident={modalIncidentPayload}
        isOpen={detailsModalOpen}
        onClose={() => setDetailsModalOpen(false)}
        onVerify={
          selectedIncident.status === 'pending'
            ? (id) => handleVerifyIncident(id)
            : undefined
        }
        onReject={
          selectedIncident.status === 'pending'
            ? (id) => handleRejectIncident(id, 'Rejected via Incident Details Modal')
            : undefined
        }
        onDispatch={
          selectedIncident.status === 'pending'
            ? (id) => handleVerifyIncident(id)
            : undefined
        }
      />

      {/* Verification Confirmation Modal Dialog */}
      {verifyModalOpen && (
        <div
          className="fixed inset-0 z-50 bg-surface-container-lowest/80 backdrop-blur-xl flex items-center justify-center p-space-md"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-w-xl w-full bg-surface-container rounded-2xl shadow-[0_20px_50px_rgba(0,0,0,0.8),0_0_30px_rgba(18,184,213,0.2)] p-space-lg flex flex-col gap-space-md">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-space-sm">
                <div className="p-space-xs rounded-xl bg-error text-on-error flex items-center justify-center shadow-lg">
                  <ShieldAlert className="w-6 h-6" />
                </div>
                <div className="flex flex-col">
                  <span className="font-headline-md text-headline-md text-on-surface">
                    Emergency Protocol Authorization
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                    Dispatch Simulation: Odisha 108/112 Integrated CAD
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setVerifyModalOpen(false)}
                className="p-1 rounded-lg bg-surface-container-high text-on-surface-variant hover:text-on-surface"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-space-sm rounded-xl bg-surface-container-low flex flex-col gap-space-xs">
              <div className="flex justify-between items-center text-on-surface">
                <span className="font-title-sm text-title-sm font-semibold">
                  Incident #{selectedIncident.id}
                </span>
                <span className="px-2 py-0.5 rounded bg-error/20 text-error font-telemetry-sm text-telemetry-sm font-bold">
                  {selectedIncident.severity}
                </span>
              </div>
              <span className="font-body-sm text-body-sm text-on-surface-variant">
                {selectedIncident.location} (GPS: {selectedIncident.gps})
              </span>
            </div>

            <div className="flex flex-col gap-space-xs">
              <div className="flex items-center justify-between">
                <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase font-bold tracking-wider">
                  Simulated CAD JSON Payload:
                </span>
                <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                  Ready to Send
                </span>
              </div>
              <pre className="p-space-sm rounded-lg bg-surface-container-lowest font-telemetry-sm text-telemetry-sm text-secondary overflow-x-auto select-all">
                {JSON.stringify(selectedIncident.cadPayload, null, 2)}
              </pre>
            </div>

            <div className="flex items-center justify-end gap-space-sm pt-space-xs">
              <button
                type="button"
                onClick={() => setVerifyModalOpen(false)}
                className="px-space-md py-space-xs rounded-xl bg-surface-container-high text-on-surface hover:bg-surface-container-highest font-title-sm text-title-sm transition-all"
              >
                Cancel &amp; Review
              </button>
              <button
                type="button"
                onClick={() => handleVerifyIncident(selectedIncident.id)}
                className="px-space-md py-space-xs rounded-xl bg-primary-container text-on-primary-container font-headline-md text-headline-md tracking-wide hover:brightness-110 shadow-lg flex items-center gap-2 transition-all"
              >
                <Send className="w-4 h-4" />
                <span>TRANSMIT DISPATCH &amp; CLEAR CORRIDOR</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Rejection Modal Dialog */}
      {rejectModalOpen && (
        <div
          className="fixed inset-0 z-50 bg-surface-container-lowest/80 backdrop-blur-xl flex items-center justify-center p-space-md"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-w-lg w-full bg-surface-container rounded-2xl shadow-[0_20px_50px_rgba(0,0,0,0.8)] p-space-lg flex flex-col gap-space-md">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-space-sm">
                <div className="p-space-xs rounded-xl bg-surface-container-highest text-on-surface-variant flex items-center justify-center">
                  <Ban className="w-6 h-6" />
                </div>
                <div className="flex flex-col">
                  <span className="font-headline-md text-headline-md text-on-surface">
                    Dismiss Candidate Alert
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Incident #{selectedIncident.id} Rejection Filing
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setRejectModalOpen(false)}
                className="p-1 rounded-lg bg-surface-container-high text-on-surface-variant hover:text-on-surface"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex flex-col gap-space-xs">
              <label className="font-title-sm text-title-sm text-on-surface">
                Select Classification Reason:
              </label>
              <div className="grid grid-cols-1 gap-2">
                {REJECT_REASONS.map((r) => (
                  <label
                    key={r.id}
                    className="flex items-center gap-space-xs p-space-xs rounded-lg bg-surface-container-low cursor-pointer hover:bg-surface-container-high"
                  >
                    <input
                      checked={rejectReason === r.id}
                      onChange={() => setRejectReason(r.id)}
                      className="text-primary accent-primary"
                      name="reject_reason"
                      type="radio"
                      value={r.id}
                    />
                    <span className="font-body-sm text-body-sm text-on-surface">{r.label}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="flex flex-col gap-space-xs">
              <label className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
                Operator Signature Note (Rajesh S.):
              </label>
              <textarea
                value={rejectNote}
                onChange={(e) => setRejectNote(e.target.value)}
                className="w-full bg-surface-container-lowest text-on-surface font-body-sm text-body-sm p-space-sm rounded-lg focus:outline-none resize-none"
                placeholder="Enter specific observations for AI model reinforcement learning..."
                rows="3"
              />
            </div>

            <div className="flex items-center justify-end gap-space-sm pt-space-xs">
              <button
                type="button"
                onClick={() => setRejectModalOpen(false)}
                className="px-space-md py-space-xs rounded-xl bg-surface-container-high text-on-surface hover:bg-surface-container-highest font-title-sm text-title-sm transition-all"
              >
                Back
              </button>
              <button
                type="button"
                onClick={() => handleRejectIncident(selectedIncident.id)}
                className="px-space-md py-space-xs rounded-xl bg-error-container text-on-error-container font-title-sm text-title-sm hover:brightness-110 shadow transition-all"
              >
                Log As False Positive
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Notification Toast Container */}
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 p-space-md rounded-xl bg-surface-container-highest text-on-surface shadow-2xl flex items-center gap-space-sm transition-all duration-300">
          {toast.isError ? (
            <Info className="w-5 h-5 text-error shrink-0" />
          ) : (
            <CheckCircle2 className="w-5 h-5 text-secondary shrink-0" />
          )}
          <div className="flex flex-col">
            <span className="font-title-sm text-title-sm font-semibold">{toast.title}</span>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              {toast.message}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
