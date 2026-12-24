import React, { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  BarChart3,
  Brain,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Download,
  GitBranch,
  Layers,
  Megaphone,
  Minus,
  RefreshCw,
  Send,
  ShieldCheck,
  Sliders,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  ARTERIAL_NODES,
  CORRIDOR_FILTERS,
  CORRIDOR_MULTIPLIERS,
  DIURNAL_HEATMAP,
  HORIZON_OPTIONS,
  HORIZON_SURGE_MULTIPLIERS,
  INTELLIGENCE_KPIS_BY_HORIZON,
  TRAFFIC_DENSITY_BASE,
} from '../data/mockOpsData';

const MAP_VIEW_MODES = [
  { id: 'heatmap', label: 'Forecast Heatmap' },
  { id: 'saturation', label: 'Saturation (v/c)' },
  { id: 'vectors', label: 'Bottleneck Vectors' },
  { id: 'greenwaves', label: 'Green Waves' },
];

export default function TrafficIntelligencePage() {
  const [horizon, setHorizon] = useState('T+15m');
  const [corridorFilter, setCorridorFilter] = useState('all');
  const [mapView, setMapView] = useState('heatmap');
  const [selectedNodeId, setSelectedNodeId] = useState('rasulgarh');

  const [simState, setSimState] = useState('idle'); // 'idle' | 'running' | 'done'
  const [interventionState, setInterventionState] = useState('idle'); // 'idle' | 'syncing' | 'done'
  const [vmsBroadcasted, setVmsBroadcasted] = useState(false);

  const kpis = INTELLIGENCE_KPIS_BY_HORIZON[horizon] || INTELLIGENCE_KPIS_BY_HORIZON['T+15m'];

  const filteredNodes = useMemo(() => {
    if (corridorFilter === 'all') return ARTERIAL_NODES;
    return ARTERIAL_NODES.filter((n) => n.corridor === corridorFilter);
  }, [corridorFilter]);

  const rankedJunctions = useMemo(() => {
    return [...filteredNodes].sort((a, b) => b.loadPct - a.loadPct);
  }, [filteredNodes]);

  const selectedNode = useMemo(() => {
    return (
      ARTERIAL_NODES.find((n) => n.id === selectedNodeId) ||
      filteredNodes[0] ||
      ARTERIAL_NODES[0]
    );
  }, [selectedNodeId, filteredNodes]);

  const chartData = useMemo(() => {
    const cMult = CORRIDOR_MULTIPLIERS[corridorFilter] ?? 1;
    const hMult = HORIZON_SURGE_MULTIPLIERS[horizon] ?? 1;
    return TRAFFIC_DENSITY_BASE.map((pt) => ({
      time: pt.time,
      actual: pt.actual !== null ? Math.round(pt.actual * cMult) : null,
      predicted: pt.predicted !== null ? Math.round(pt.predicted * cMult * hMult) : null,
      confLow: pt.confLow !== null ? Math.round(pt.confLow * cMult * hMult) : null,
      confHigh: pt.confHigh !== null ? Math.round(pt.confHigh * cMult * hMult) : null,
    }));
  }, [corridorFilter, horizon]);

  const peakPrediction = useMemo(() => {
    const peakPoint = chartData.find((d) => d.time === '14:45') || chartData[6];
    return peakPoint?.predicted ?? 2100;
  }, [chartData]);

  const handleSimulateRetiming = () => {
    if (simState === 'running') return;
    setSimState('running');
    setTimeout(() => {
      setSimState('done');
      setTimeout(() => setSimState('idle'), 3500);
    }, 1100);
  };

  const handleApplyIntervention = () => {
    if (interventionState === 'syncing') return;
    setInterventionState('syncing');
    setTimeout(() => {
      setInterventionState('done');
      setTimeout(() => setInterventionState('idle'), 3000);
    }, 900);
  };

  const handleBroadcastVms = () => {
    setVmsBroadcasted(true);
    setTimeout(() => setVmsBroadcasted(false), 2800);
  };

  const handleExportReport = () => {
    const payload = {
      generatedAt: new Date().toISOString(),
      syntheticNotice: 'DEMO SIMULATION — Synthetic ML forecast export',
      horizon,
      corridorFilter,
      kpis,
      selectedJunction: selectedNode,
      densityForecast: chartData,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `odisha-traffic-intelligence-${horizon.toLowerCase()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const statusColorClass = (status) => {
    if (status === 'critical') return 'text-error';
    if (status === 'warning') return 'text-tertiary';
    if (status === 'moderate') return 'text-on-surface';
    return 'text-secondary';
  };

  const statusDotClass = (status) => {
    if (status === 'critical') return 'bg-error';
    if (status === 'warning') return 'bg-tertiary';
    if (status === 'moderate') return 'bg-primary';
    return 'bg-secondary';
  };

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {/* Top Predictive Controls & Intelligence Banner */}
      <div className="flex flex-col gap-space-md mb-space-lg">
        <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-space-md pt-space-xs">
          <div className="flex flex-col gap-space-xs">
            <div className="flex flex-wrap items-center gap-space-xs">
              <span className="px-space-sm py-0.5 rounded-full bg-surface-container-high text-primary font-badge-label text-badge-label tracking-wider uppercase flex items-center gap-1.5 shadow-sm">
                <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                Predictive Engine: Simulated LSTM+GNN prototype (demo)
              </span>
              <span className="px-space-sm py-0.5 rounded-full bg-surface-container-high text-tertiary font-badge-label text-badge-label tracking-wider uppercase">
                Horizon: {horizon}
              </span>
              <span className="px-space-sm py-0.5 rounded-full bg-error-container/40 text-error font-badge-label text-badge-label tracking-wider uppercase">
                DEMO SIMULATION ACTIVE • SYNTHETIC ML FORECASTS
              </span>
            </div>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-4xl">
              Predictive arterial modeling, micro-simulation of flow bottlenecks, and machine-learning
              congestion forecasting across Bhubaneswar urban corridors.
            </p>
          </div>

          {/* Action & Horizon Controls */}
          <div className="flex flex-wrap items-center gap-space-sm self-start xl:self-center">
            <div className="flex items-center p-1 rounded-xl bg-surface-container-low shadow-inner">
              {HORIZON_OPTIONS.map((opt) => {
                const active = horizon === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setHorizon(opt.id)}
                    className={`px-space-sm py-1 rounded-lg font-telemetry-sm text-telemetry-sm transition-all ${
                      active
                        ? 'bg-primary-container text-on-primary-container shadow-sm font-semibold'
                        : 'text-on-surface-variant hover:text-on-surface'
                    }`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>

            <button
              type="button"
              onClick={handleSimulateRetiming}
              disabled={simState === 'running'}
              className={`flex items-center gap-space-xs px-space-md py-2 rounded-xl font-headline-md text-title-sm active:scale-95 transition-all shadow-lg ${
                simState === 'done'
                  ? 'bg-secondary text-on-secondary shadow-secondary/20'
                  : 'bg-primary text-on-primary hover:brightness-110 shadow-primary/20'
              }`}
            >
              {simState === 'running' ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Calculating GNN Offsets...</span>
                </>
              ) : simState === 'done' ? (
                <>
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Signal Strategy Ready (-22% Delay)</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Simulate Signal Retiming</span>
                </>
              )}
            </button>

            <button
              type="button"
              onClick={handleExportReport}
              title="Export Prediction Report (JSON)"
              className="p-2 rounded-xl bg-surface-container-high hover:bg-surface-bright text-on-surface-variant hover:text-on-surface transition-colors shadow-sm"
            >
              <Download className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Corridor Filter Bar */}
        <div className="flex flex-wrap items-center justify-between gap-space-sm px-space-md py-space-xs rounded-xl bg-surface-container-low/80 backdrop-blur-md">
          <div className="flex items-center gap-space-xs flex-wrap">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase mr-1">
              Corridor Filter:
            </span>
            {CORRIDOR_FILTERS.map((cf) => {
              const active = corridorFilter === cf.id;
              return (
                <button
                  key={cf.id}
                  type="button"
                  onClick={() => setCorridorFilter(cf.id)}
                  className={`px-space-sm py-1 rounded-lg font-telemetry-sm text-telemetry-sm transition-all ${
                    active
                      ? 'bg-primary text-on-primary font-semibold shadow-sm'
                      : 'bg-surface-container-high/70 text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  {cf.label}
                </button>
              );
            })}
          </div>
          <span className="font-telemetry-sm text-telemetry-sm text-secondary">
            Showing {filteredNodes.length} of {ARTERIAL_NODES.length} Monitored Junctions
          </span>
        </div>
      </div>

      {/* Row 1: KPI Telemetry Cards (4-column Grid) */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-space-md mb-space-lg">
        {/* Card 1: Network Road Occupancy */}
        <div className="p-space-md rounded-xl bg-surface-container-low/90 backdrop-blur-xl flex flex-col justify-between shadow-md">
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                Network Road Occupancy
              </span>
              <span className="font-telemetry-lg text-telemetry-lg text-on-surface mt-1 flex items-baseline gap-2">
                {kpis.occupancyPct}%
                <span className="font-telemetry-sm text-telemetry-sm text-tertiary flex items-center font-medium gap-0.5">
                  <TrendingUp className="w-3.5 h-3.5" />
                  {kpis.occupancyDelta}
                </span>
              </span>
            </div>
            <div className="relative w-12 h-12 flex items-center justify-center">
              <svg className="w-12 h-12 -rotate-90" viewBox="0 0 36 36">
                <path
                  className="text-surface-container-highest"
                  d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="3.5"
                />
                <path
                  className="text-primary transition-all duration-700"
                  d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                  fill="none"
                  stroke="currentColor"
                  strokeDasharray={`${kpis.occupancyPct}, 100`}
                  strokeLinecap="round"
                  strokeWidth="3.5"
                />
              </svg>
              <Activity className="w-4 h-4 absolute text-primary" />
            </div>
          </div>
          <div className="flex items-center justify-between pt-space-sm mt-space-sm bg-surface-container/40 rounded-lg px-2 py-1">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              Threshold Alert: 75%
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              14 Corridors Monitored
            </span>
          </div>
        </div>

        {/* Card 2: AI Predicted Bottlenecks */}
        <div className="p-space-md rounded-xl bg-surface-container-low/90 backdrop-blur-xl flex flex-col justify-between shadow-md">
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                AI Bottlenecks ({horizon})
              </span>
              <div className="flex items-baseline gap-2 mt-1 flex-wrap">
                <span className="font-telemetry-lg text-telemetry-lg text-on-surface">
                  {kpis.bottlenecksCount} Junctions
                </span>
                <span className="px-1.5 py-0.5 rounded bg-error-container/60 text-error font-telemetry-sm text-telemetry-sm font-semibold">
                  {kpis.severeCount} Severe
                </span>
                <span className="px-1.5 py-0.5 rounded bg-tertiary-container/30 text-tertiary font-telemetry-sm text-telemetry-sm font-semibold">
                  {kpis.emergingCount} Emerging
                </span>
              </div>
            </div>
            <div className="w-10 h-10 rounded-xl bg-error-container/20 flex items-center justify-center text-error shrink-0">
              <AlertTriangle className="w-5 h-5 animate-pulse" />
            </div>
          </div>
          <div className="flex items-center justify-between pt-space-sm mt-space-sm bg-surface-container/40 rounded-lg px-2 py-1">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant truncate">
              {kpis.bottleneckSummary}
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-primary shrink-0">
              Conf: {kpis.confidencePct}%
            </span>
          </div>
        </div>

        {/* Card 3: Model Calibration Error */}
        <div className="p-space-md rounded-xl bg-surface-container-low/90 backdrop-blur-xl flex flex-col justify-between shadow-md">
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                Model Calibration Error
              </span>
              <span className="font-telemetry-lg text-telemetry-lg text-secondary mt-1 flex items-baseline gap-2">
                {kpis.calibrationError}
                <span className="font-badge-label text-badge-label text-secondary uppercase bg-secondary-container/20 px-1.5 py-0.5 rounded">
                  High Precision
                </span>
              </span>
            </div>
            <div className="w-10 h-10 rounded-xl bg-surface-container flex items-center justify-center text-secondary shrink-0">
              <Sliders className="w-5 h-5" />
            </div>
          </div>
          <div className="flex items-center justify-between pt-space-sm mt-space-sm bg-surface-container/40 rounded-lg px-2 py-1">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              {kpis.calibrationDetail}
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              Continuous GNN
            </span>
          </div>
        </div>

        {/* Card 4: Signal Optimization Potential */}
        <div className="p-space-md rounded-xl bg-surface-container-low/90 backdrop-blur-xl flex flex-col justify-between shadow-md">
          <div className="flex items-start justify-between">
            <div className="flex flex-col">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                Signal Optimization Gain
              </span>
              <span className="font-telemetry-lg text-telemetry-lg text-primary mt-1 flex items-baseline gap-1">
                {kpis.optimizationGain}
                <span className="font-title-sm text-title-sm text-on-surface-variant font-normal">
                  Travel Delay
                </span>
              </span>
            </div>
            <div className="w-10 h-10 rounded-xl bg-primary-container/20 flex items-center justify-center text-primary shrink-0">
              <GitBranch className="w-5 h-5" />
            </div>
          </div>
          <div className="flex items-center justify-between pt-space-sm mt-space-sm bg-surface-container/40 rounded-lg px-2 py-1">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              Green Wave Ready
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-primary">
              Janpath &amp; NH-16
            </span>
          </div>
        </div>
      </div>

      {/* Main Content Layout (8 cols / 4 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
        {/* Left Column */}
        <div className="lg:col-span-8 flex flex-col gap-space-lg">
          {/* Section A: Geospatial Predictive Heatmap Canvas */}
          <div className="rounded-xl bg-surface-container-low overflow-hidden shadow-xl flex flex-col">
            <div className="px-space-md py-space-sm bg-surface-container flex flex-wrap items-center justify-between gap-space-sm">
              <div className="flex items-center gap-space-sm">
                <Layers className="w-4 h-4 text-primary" />
                <span className="font-headline-md text-title-sm text-on-surface">
                  Bhubaneswar Urban Arterials — Predictive Flow Grid
                </span>
                <span className="px-2 py-0.5 rounded-full bg-surface-container-high text-secondary font-telemetry-sm text-telemetry-sm">
                  GIS Live Feed
                </span>
              </div>

              <div className="flex items-center gap-1 bg-surface-container-lowest p-1 rounded-lg flex-wrap">
                {MAP_VIEW_MODES.map((mode) => (
                  <button
                    key={mode.id}
                    type="button"
                    onClick={() => setMapView(mode.id)}
                    className={`px-2 py-1 rounded font-badge-label text-badge-label uppercase transition-colors ${
                      mapView === mode.id
                        ? 'text-primary bg-surface-container-high'
                        : 'text-on-surface-variant hover:text-on-surface'
                    }`}
                  >
                    {mode.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="relative w-full h-[460px] bg-surface-container-lowest overflow-hidden select-none">
              <svg className="absolute inset-0 w-full h-full" xmlns="http://www.w3.org/2000/svg">
                <defs>
                  <pattern height="40" id="ti-grid" patternUnits="userSpaceOnUse" width="40">
                    <path
                      className="text-surface-container/40"
                      d="M 40 0 L 0 0 0 40"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="0.8"
                    />
                  </pattern>
                  <filter height="140%" id="ti-glow-red" width="140%" x="-20%" y="-20%">
                    <feGaussianBlur result="blur" stdDeviation="3" />
                    <feMerge>
                      <feMergeNode in="blur" />
                      <feMergeNode in="SourceGraphic" />
                    </feMerge>
                  </filter>
                  <filter height="140%" id="ti-glow-teal" width="140%" x="-20%" y="-20%">
                    <feGaussianBlur result="blur" stdDeviation="3" />
                    <feMerge>
                      <feMergeNode in="blur" />
                      <feMergeNode in="SourceGraphic" />
                    </feMerge>
                  </filter>
                </defs>

                <rect fill="url(#ti-grid)" height="100%" width="100%" />

                <path
                  className="text-surface-container-high"
                  d="M 50 120 L 760 140 M 120 420 L 700 390 M 140 30 L 220 440 M 640 40 L 590 420"
                  fill="none"
                  stroke="currentColor"
                  strokeDasharray="4 4"
                  strokeWidth="1.5"
                />

                {/* Janpath Corridor */}
                <path
                  className="text-secondary"
                  d="M 180 380 Q 250 280 340 220 T 490 170"
                  fill="none"
                  filter="url(#ti-glow-teal)"
                  opacity={corridorFilter === 'all' || corridorFilter === 'janpath' ? 0.9 : 0.25}
                  stroke="currentColor"
                  strokeLinecap="round"
                  strokeWidth={mapView === 'greenwaves' ? 8 : 6}
                />
                <path
                  className="text-on-secondary"
                  d="M 180 380 Q 250 280 340 220 T 490 170"
                  fill="none"
                  stroke="currentColor"
                  strokeDasharray="8 24"
                  strokeLinecap="round"
                  strokeWidth="2"
                />

                {/* Jayadev Vihar -> Patia Infocity */}
                <path
                  className="text-tertiary"
                  d="M 340 220 L 380 90 L 440 20"
                  fill="none"
                  opacity={corridorFilter === 'all' || corridorFilter === 'jayadev' ? 0.9 : 0.25}
                  stroke="currentColor"
                  strokeLinecap="round"
                  strokeWidth="5"
                />

                {/* Rasulgarh Square to Vani Vihar (NH-16) */}
                <path
                  className="text-error"
                  d="M 490 170 L 680 240"
                  fill="none"
                  filter="url(#ti-glow-red)"
                  opacity={corridorFilter === 'all' || corridorFilter === 'nh16' ? 1 : 0.25}
                  stroke="currentColor"
                  strokeLinecap="round"
                  strokeWidth={mapView === 'vectors' ? 9 : 7}
                />

                {/* Khandagiri Chowk West */}
                <path
                  className="text-tertiary"
                  d="M 60 290 L 260 250"
                  fill="none"
                  opacity={corridorFilter === 'all' || corridorFilter === 'khandagiri' ? 0.85 : 0.25}
                  stroke="currentColor"
                  strokeLinecap="round"
                  strokeWidth="5"
                />

                {/* Cuttack Link Toll */}
                <path
                  className="text-secondary"
                  d="M 680 240 L 820 280"
                  fill="none"
                  opacity={corridorFilter === 'all' || corridorFilter === 'nh16' ? 0.85 : 0.25}
                  stroke="currentColor"
                  strokeLinecap="round"
                  strokeWidth="5"
                />
              </svg>

              {/* Interactive Map Nodes */}
              {filteredNodes.map((node) => {
                const isSelected = node.id === selectedNode.id;
                if (node.id === 'rasulgarh') {
                  return (
                    <button
                      key={node.id}
                      type="button"
                      onClick={() => setSelectedNodeId(node.id)}
                      style={{ top: node.top, left: node.left }}
                      className="absolute flex flex-col items-start z-20 text-left group cursor-pointer"
                    >
                      <div className="relative flex items-center justify-center -ml-3 -mt-3 mb-1">
                        <span className="animate-ping absolute inline-flex h-8 w-8 rounded-full bg-error opacity-40" />
                        <span className="relative inline-flex rounded-full h-4 w-4 bg-error shadow-lg" />
                      </div>
                      <div
                        className={`p-space-sm rounded-xl bg-surface-container-high/95 backdrop-blur-xl shadow-2xl flex flex-col gap-1 max-w-xs transition-all ${
                          isSelected ? 'ring-2 ring-error' : ''
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="flex items-center gap-1 font-badge-label text-badge-label text-error uppercase">
                            <AlertTriangle className="w-3 h-3" /> Severe Bottleneck {horizon}
                          </span>
                          <span className="font-telemetry-sm text-telemetry-sm bg-error-container text-on-error-container px-1.5 py-0.5 rounded font-bold">
                            {node.loadPct}% Load
                          </span>
                        </div>
                        <span className="font-headline-md text-title-sm text-on-surface font-bold leading-tight">
                          Rasulgarh Sq. → Vani Vihar
                        </span>
                        <div className="grid grid-cols-2 gap-1 text-on-surface-variant font-telemetry-sm text-telemetry-sm pt-1">
                          <span>
                            Avg Speed: <strong className="text-error">{node.speed} km/h</strong>
                          </span>
                          <span>
                            Volume: <strong className="text-on-surface">{node.volume}</strong>
                          </span>
                        </div>
                        <div className="mt-1 bg-surface-container-lowest/60 p-1.5 rounded text-on-surface-variant font-telemetry-sm text-telemetry-sm">
                          Queue expected:{' '}
                          <span className="text-tertiary font-bold">{node.queueExpected}</span>
                        </div>
                      </div>
                    </button>
                  );
                }

                return (
                  <button
                    key={node.id}
                    type="button"
                    onClick={() => setSelectedNodeId(node.id)}
                    style={{ top: node.top, left: node.left }}
                    className="absolute flex flex-col items-start group cursor-pointer text-left"
                  >
                    <div
                      className={`flex items-center gap-1.5 px-2 py-1 rounded bg-surface-container/90 backdrop-blur-md shadow-md text-on-surface hover:bg-surface-bright transition-all ${
                        isSelected ? 'ring-2 ring-primary' : ''
                      }`}
                    >
                      <span
                        className={`w-2 h-2 rounded-full ${statusDotClass(node.status)} ${
                          node.status === 'warning' ? 'animate-pulse' : ''
                        }`}
                      />
                      <span className="font-title-sm text-title-sm">{node.name}</span>
                      <span
                        className={`font-telemetry-sm text-telemetry-sm ${statusColorClass(
                          node.status
                        )}`}
                      >
                        {mapView === 'saturation' ? `v/c ${node.vcRatio}` : `${node.speed} km/h`}
                      </span>
                    </div>
                    {node.id === 'master-canteen' && (
                      <span className="font-telemetry-sm text-telemetry-sm text-secondary bg-surface-container-lowest/80 px-1 mt-0.5 rounded">
                        Green Wave Active
                      </span>
                    )}
                    {node.id === 'jayadev' && (
                      <span className="font-telemetry-sm text-telemetry-sm text-error bg-surface-container-lowest/80 px-1 mt-0.5 rounded">
                        Spillover Risk: High
                      </span>
                    )}
                    {node.id === 'khandagiri' && (
                      <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant bg-surface-container-lowest/80 px-1 mt-0.5 rounded">
                        v/c: {node.vcRatio}
                      </span>
                    )}
                  </button>
                );
              })}

              {/* Floating Map Legend HUD */}
              <div className="absolute bottom-space-md left-space-md p-space-sm rounded-xl bg-surface-container/85 backdrop-blur-xl shadow-lg flex flex-col gap-1.5 z-10">
                <span className="font-badge-label text-badge-label uppercase text-on-surface-variant tracking-wider">
                  Predictive Arterial Velocity
                </span>
                <div className="flex flex-wrap items-center gap-space-sm font-telemetry-sm text-telemetry-sm text-on-surface">
                  <span className="flex items-center gap-1">
                    <span className="w-3 h-2 rounded-sm bg-secondary" /> &gt; 40 km/h (Fluid)
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-3 h-2 rounded-sm bg-tertiary" /> 20 - 40 km/h (Dense)
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-3 h-2 rounded-sm bg-error" /> &lt; 20 km/h (Gridlock)
                  </span>
                </div>
              </div>

              {/* Active Simulation Scenario HUD */}
              <div className="hidden sm:flex absolute bottom-space-md right-space-md p-space-sm rounded-xl bg-surface-container-high/90 backdrop-blur-xl shadow-lg items-center gap-space-sm z-10">
                <RefreshCw className="w-4 h-4 text-primary animate-spin" style={{ animationDuration: '8s' }} />
                <div className="flex flex-col">
                  <span className="font-badge-label text-badge-label text-primary uppercase">
                    Scenario: Commuter Peak + Rain Influx
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    Step: {horizon} forward simulation (GNN Node 04)
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Section B: Recharts Actual vs Predicted Traffic Density */}
          <div className="p-space-md rounded-xl bg-surface-container-low overflow-hidden shadow-xl flex flex-col">
            <div className="flex flex-wrap items-center justify-between gap-space-sm mb-space-md">
              <div className="flex flex-col">
                <div className="flex items-center gap-space-xs">
                  <BarChart3 className="w-4 h-4 text-secondary" />
                  <span className="font-headline-md text-headline-md text-on-surface">
                    Actual vs Predicted Traffic Density (Vehicles / Hr)
                  </span>
                </div>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  {CORRIDOR_FILTERS.find((c) => c.id === corridorFilter)?.label} • 12:00 IST to 16:00 IST
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-space-md font-telemetry-sm text-telemetry-sm">
                <div className="flex items-center gap-1.5 text-primary">
                  <span className="w-3 h-0.5 bg-primary" />
                  <span>Actual Real-Time Volume</span>
                </div>
                <div className="flex items-center gap-1.5 text-tertiary">
                  <span className="w-3 h-0.5 border-t-2 border-dashed border-tertiary" />
                  <span>Simulated forecast (demo model)</span>
                </div>
                <div className="flex items-center gap-1.5 text-on-surface-variant">
                  <span className="w-3 h-2 bg-surface-container-highest rounded-sm" />
                  <span>Confidence Band (±4%)</span>
                </div>
              </div>
            </div>

            <div className="w-full h-64 relative bg-surface-container-lowest/50 rounded-lg p-space-sm">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData} margin={{ top: 16, right: 16, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="predFillGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ffb955" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#ffb955" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="4 4" stroke="rgba(188,201,205,0.12)" />
                  <XAxis
                    dataKey="time"
                    tick={{ fill: '#869397', fontSize: 11, fontFamily: 'JetBrains Mono' }}
                    axisLine={{ stroke: 'rgba(188,201,205,0.2)' }}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fill: '#869397', fontSize: 11, fontFamily: 'JetBrains Mono' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#16202f',
                      border: '1px solid rgba(76,215,245,0.25)',
                      borderRadius: '0.75rem',
                      fontFamily: 'JetBrains Mono',
                      fontSize: '12px',
                      color: '#d8e3f7',
                    }}
                  />
                  <ReferenceLine
                    x="14:30 (NOW)"
                    stroke="#4cd7f5"
                    strokeDasharray="3 3"
                    strokeWidth={1.5}
                  />
                  <Area
                    type="monotone"
                    dataKey="confHigh"
                    stroke="none"
                    fill="#2b3545"
                    fillOpacity={0.35}
                    connectNulls
                    name="Upper Bound"
                  />
                  <Area
                    type="monotone"
                    dataKey="predicted"
                    stroke="#ffb955"
                    strokeWidth={2.5}
                    strokeDasharray="5 5"
                    fill="url(#predFillGrad)"
                    connectNulls
                    name="AI Predicted (veh/hr)"
                  />
                  <Line
                    type="monotone"
                    dataKey="actual"
                    stroke="#4cd7f5"
                    strokeWidth={3}
                    dot={{ r: 3, fill: '#4cd7f5' }}
                    connectNulls
                    name="Actual Volume (veh/hr)"
                  />
                </ComposedChart>
              </ResponsiveContainer>

              <div className="hidden sm:flex absolute top-3 right-6 p-space-xs rounded-lg bg-surface-container-high/90 backdrop-blur-md shadow-md text-on-surface items-center gap-1.5 pointer-events-none">
                <span className="w-2 h-2 rounded-full bg-tertiary animate-pulse" />
                <div className="flex flex-col">
                  <span className="font-telemetry-sm text-telemetry-sm font-semibold text-tertiary">
                    14:45 IST: Predicted Peak Ingress
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    {peakPrediction.toLocaleString()} veh/hr (Δ +24% surge)
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="lg:col-span-4 flex flex-col gap-space-lg">
          {/* Section C: AI Predictive Bottleneck Deep-Dive Card */}
          <div className="p-space-md rounded-xl bg-surface-container-low shadow-xl flex flex-col gap-space-md relative overflow-hidden">
            <div className="absolute -top-12 -right-12 w-40 h-40 bg-error/10 rounded-full blur-3xl pointer-events-none" />
            <div className="flex items-start justify-between">
              <div className="flex flex-col">
                <span className="font-badge-label text-badge-label text-error uppercase tracking-wider flex items-center gap-1">
                  <AlertTriangle className="w-3.5 h-3.5" /> Predicted Congestion •{' '}
                  {selectedNode.status === 'critical' ? 'High Priority' : 'Monitored'}
                </span>
                <span className="font-headline-md text-headline-md text-on-surface font-bold mt-1">
                  {selectedNode.name}
                </span>
              </div>
              <span
                className={`px-2 py-0.5 rounded-full font-telemetry-sm text-telemetry-sm font-bold uppercase ${
                  selectedNode.status === 'critical'
                    ? 'bg-error-container text-on-error-container'
                    : selectedNode.status === 'warning'
                    ? 'bg-tertiary-container text-on-tertiary-container'
                    : 'bg-secondary-container text-on-secondary-container'
                }`}
              >
                {selectedNode.status}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-space-sm p-space-sm rounded-lg bg-surface-container">
              <div className="flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  Forecast Window
                </span>
                <span className="font-telemetry-md text-telemetry-md text-on-surface font-semibold">
                  {horizon} (14:45 IST)
                </span>
              </div>
              <div className="flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  AI Model Confidence
                </span>
                <span className="font-telemetry-md text-telemetry-md text-secondary font-semibold">
                  {kpis.confidencePct}% GNN Score
                </span>
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
                Root Cause Diagnostics:
              </span>
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 flex items-start gap-space-sm">
                <Brain className="w-4 h-4 text-tertiary mt-0.5 shrink-0" />
                <p className="font-body-sm text-body-sm text-on-surface">{selectedNode.rootCause}</p>
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase tracking-wider">
                AI Recommended Countermeasure:
              </span>
              <div className="p-space-sm rounded-lg bg-surface-container flex flex-col gap-1">
                <div className="flex items-center gap-1.5 text-on-surface font-title-sm text-title-sm">
                  <Activity className="w-4 h-4 text-primary" />
                  <span>Dynamic Phase Adjustment</span>
                </div>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  {selectedNode.countermeasure}
                </p>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row items-center gap-space-xs pt-space-xs">
              <button
                type="button"
                onClick={handleApplyIntervention}
                className={`w-full flex items-center justify-center gap-space-xs px-space-sm py-2 rounded-lg font-headline-md text-title-sm active:scale-95 transition-all shadow-md ${
                  interventionState === 'done'
                    ? 'bg-secondary text-on-secondary'
                    : 'bg-primary text-on-primary hover:brightness-110'
                }`}
              >
                {interventionState === 'syncing' ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Syncing Controller...</span>
                  </>
                ) : interventionState === 'done' ? (
                  <>
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Green Wave Broadcasted!</span>
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    <span>Apply Adaptive Signal</span>
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={handleBroadcastVms}
                className={`w-full flex items-center justify-center gap-space-xs px-space-sm py-2 rounded-lg font-headline-md text-title-sm transition-all shadow-sm ${
                  vmsBroadcasted
                    ? 'bg-tertiary text-on-tertiary'
                    : 'bg-surface-container-high hover:bg-surface-bright text-on-surface'
                }`}
              >
                <Megaphone className="w-4 h-4" />
                <span>{vmsBroadcasted ? 'VMS Advisory Sent' : 'Broadcast VMS'}</span>
              </button>
            </div>
          </div>

          {/* Section D: High-Traffic Junction Ingress Ranking */}
          <div className="p-space-md rounded-xl bg-surface-container-low shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <BarChart3 className="w-4 h-4 text-tertiary" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Junction Ingress Ranking
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                Ranked by v/c Load
              </span>
            </div>

            <div className="flex flex-col gap-1.5">
              {rankedJunctions.map((j, idx) => {
                const isSelected = j.id === selectedNode.id;
                return (
                  <button
                    key={j.id}
                    type="button"
                    onClick={() => setSelectedNodeId(j.id)}
                    className={`p-space-xs px-space-sm rounded-lg flex items-center justify-between transition-colors text-left ${
                      isSelected
                        ? 'bg-surface-container-high ring-1 ring-primary'
                        : 'bg-surface-container hover:bg-surface-container-high'
                    }`}
                  >
                    <div className="flex items-center gap-space-sm">
                      <span
                        className={`font-telemetry-md text-telemetry-md font-bold w-5 ${statusColorClass(
                          j.status
                        )}`}
                      >
                        {String(idx + 1).padStart(2, '0')}
                      </span>
                      <div className="flex flex-col">
                        <span className="font-title-sm text-title-sm text-on-surface">{j.name}</span>
                        <span
                          className={`font-telemetry-sm text-telemetry-sm flex items-center gap-0.5 ${statusColorClass(
                            j.status
                          )}`}
                        >
                          {j.trend.includes('Spiking') || j.trend.includes('Rising') ? (
                            <ArrowUp className="w-3 h-3" />
                          ) : j.trend.includes('Declining') ? (
                            <ArrowDown className="w-3 h-3" />
                          ) : j.trend.includes('Fluid') || j.trend.includes('Free') ? (
                            <Check className="w-3 h-3" />
                          ) : (
                            <Minus className="w-3 h-3" />
                          )}
                          {j.trend}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-space-md">
                      <div className="flex flex-col text-right">
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          Load
                        </span>
                        <span
                          className={`font-telemetry-md text-telemetry-md font-bold ${statusColorClass(
                            j.status
                          )}`}
                        >
                          {j.loadPct}%
                        </span>
                      </div>
                      <div className="flex flex-col text-right w-16">
                        <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          Speed
                        </span>
                        <span className="font-telemetry-md text-telemetry-md font-semibold text-on-surface">
                          {j.speed} km/h
                        </span>
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Section E: Hourly Congestion Heatmap Matrix */}
          <div className="p-space-md rounded-xl bg-surface-container-low shadow-xl flex flex-col gap-space-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <Calendar className="w-4 h-4 text-primary" />
                <span className="font-headline-md text-headline-md text-on-surface">
                  Bhubaneswar Diurnal Rhythm
                </span>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-tertiary">
                Peak: 18:00 - 20:30
              </span>
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Historical vs predicted density bars across city corridors. Current time highlighted
              with active warning.
            </p>
            <div className="grid grid-cols-8 sm:grid-cols-16 gap-1 pt-1">
              {DIURNAL_HEATMAP.map((bar) => {
                const bgClass =
                  bar.level === 'critical'
                    ? 'bg-error'
                    : bar.level === 'high'
                    ? 'bg-error-container/80'
                    : bar.level === 'moderate'
                    ? 'bg-tertiary-container/75'
                    : 'bg-secondary-container/50';
                return (
                  <div key={bar.hour} className="flex flex-col items-center gap-1">
                    <div
                      title={`${bar.label} (${bar.load}%)`}
                      className={`w-full h-8 rounded-sm ${bgClass} ${
                        bar.isCurrent ? 'ring-2 ring-primary' : ''
                      }`}
                    />
                    <span
                      className={`font-telemetry-sm text-telemetry-sm scale-90 ${
                        bar.isCurrent
                          ? 'text-primary font-bold'
                          : bar.level === 'critical'
                          ? 'text-error font-bold'
                          : 'text-on-surface-variant'
                      }`}
                    >
                      {bar.hour}
                    </span>
                  </div>
                );
              })}
            </div>
            <div className="flex items-center justify-between pt-1 px-1 bg-surface-container rounded-lg p-space-xs text-on-surface-variant font-telemetry-sm text-telemetry-sm">
              <span className="flex items-center gap-1 text-tertiary font-semibold">
                <Clock className="w-3.5 h-3.5" /> Evening Peak Inbound: T-90m
              </span>
              <span>Max expected load: 96%</span>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Regulatory & Demonstration Compliance Notice */}
      <div className="mt-space-lg p-space-sm px-space-md rounded-xl bg-surface-container-high/40 backdrop-blur-md flex flex-col sm:flex-row items-center justify-between gap-space-sm">
        <div className="flex items-center gap-space-sm">
          <ShieldCheck className="w-4 h-4 text-tertiary shrink-0" />
          <p className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <strong className="text-on-surface">DEMO NOTICE:</strong> AI congestion predictions are
            simulated machine-learning models for smart city evaluation. System demonstrates
            prospective integration with Bhubaneswar ICMC (Integrated Command &amp; Control Center).
          </p>
        </div>
        <div className="flex items-center gap-space-md font-telemetry-sm text-telemetry-sm text-on-surface-variant shrink-0">
          <span>Latency: 28ms</span>
          <span className="text-secondary flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-secondary" /> GNN Sync Active
          </span>
        </div>
      </div>
    </div>
  );
}
