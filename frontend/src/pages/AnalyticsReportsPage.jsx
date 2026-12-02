import React, { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Ambulance,
  Brain,
  Calendar,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  Download,
  Eye,
  FileCode2,
  FileText,
  Filter,
  Gauge,
  Hammer,
  Info,
  Leaf,
  RefreshCw,
  ShieldCheck,
  TrendingDown,
  X,
  Zap,
} from 'lucide-react';
import {
  Bar,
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
  ANALYTICS_CORRIDORS,
  ANALYTICS_DATE_RANGES,
  ANALYTICS_SEVERITIES,
  ANALYTICS_SHIFTS,
  ARTERIAL_PERFORMANCE_ROWS,
  BLACKSPOT_CLUSTERS,
  COMPLIANCE_DOSSIERS,
  SLA_TIERS,
  WEEKLY_SLA_SERIES,
} from '../data/mockAdminData';

const DATE_MULTIPLIER = {
  'Last 30 Days (01 Nov - 01 Dec 2026)': 1,
  'Last 7 Days (24 Nov - 01 Dec 2026)': 0.28,
  'Q3 FY2026-27 Comprehensive': 2.85,
  'Year to Date (YTD 2026)': 9.4,
};

const CORRIDOR_MULTIPLIER = {
  'All Corridors': 1,
  'NH-16 Flyover': 0.45,
  'Janpath Corridor': 0.35,
  'Cuttack-Puri Bypass': 0.2,
};

function CustomAnalyticsTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-xl bg-surface-container-high/95 backdrop-blur-xl p-space-sm shadow-xl border border-outline-variant/40 text-body-sm">
      <div className="font-telemetry-sm text-telemetry-sm text-primary font-bold mb-1">
        {label}
      </div>
      {payload.map((entry) => (
        <div
          key={entry.dataKey}
          className="flex items-center justify-between gap-space-md font-telemetry-sm text-telemetry-sm text-on-surface"
        >
          <span className="flex items-center gap-1.5">
            <span
              className="h-2 w-2 rounded-full"
              style={{ backgroundColor: entry.color }}
            />
            {entry.name}:
          </span>
          <span className="font-bold">
            {entry.dataKey === 'sla' ? `${entry.value} min` : entry.value}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function AnalyticsReportsPage() {
  const [dateRange, setDateRange] = useState(ANALYTICS_DATE_RANGES[0]);
  const [corridor, setCorridor] = useState('All Corridors');
  const [shift, setShift] = useState(ANALYTICS_SHIFTS[0]);
  const [severity, setSeverity] = useState('All Severities');
  const [exportState, setExportState] = useState('idle'); // idle | exporting
  const [reportState, setReportState] = useState('idle'); // idle | compiling | ready
  const [previewDossier, setPreviewDossier] = useState(null);
  const [toastMsg, setToastMsg] = useState(null);

  const showToast = (msg) => {
    setToastMsg(msg);
    setTimeout(() => {
      setToastMsg((prev) => (prev === msg ? null : prev));
    }, 3000);
  };

  const scaleFactor = useMemo(() => {
    const d = DATE_MULTIPLIER[dateRange] ?? 1;
    const c = CORRIDOR_MULTIPLIER[corridor] ?? 1;
    const s = shift.startsWith('All') ? 1 : 0.42;
    return d * c * s;
  }, [dateRange, corridor, shift]);

  const chartData = useMemo(() => {
    return WEEKLY_SLA_SERIES.map((row) => ({
      week: row.week,
      critical:
        severity === 'All Severities' || severity === 'Critical (P1)'
          ? Math.max(1, Math.round(row.critical * scaleFactor))
          : 0,
      moderate:
        severity === 'All Severities' || severity === 'Moderate (P2)'
          ? Math.max(1, Math.round(row.moderate * scaleFactor))
          : 0,
      minor:
        severity === 'All Severities' || severity === 'Minor (P3)'
          ? Math.max(1, Math.round(row.minor * scaleFactor))
          : 0,
      sla: Number(
        Math.max(
          2.6,
          row.sla - (corridor === 'Cuttack-Puri Bypass' ? 0.3 : corridor === 'Janpath Corridor' ? 0.15 : 0)
        ).toFixed(1)
      ),
    }));
  }, [scaleFactor, severity, corridor]);

  const kpis = useMemo(() => {
    const baseCritical = Math.max(1, Math.round(18 * scaleFactor));
    const baseModerate = Math.max(2, Math.round(46 * scaleFactor));
    const baseMinor = Math.max(3, Math.round(78 * scaleFactor));
    const total =
      severity === 'Critical (P1)'
        ? baseCritical
        : severity === 'Moderate (P2)'
        ? baseModerate
        : severity === 'Minor (P3)'
        ? baseMinor
        : baseCritical + baseModerate + baseMinor;

    const avgSla =
      corridor === 'Cuttack-Puri Bypass'
        ? '3.2'
        : corridor === 'Janpath Corridor'
        ? '3.5'
        : corridor === 'NH-16 Flyover'
        ? '4.0'
        : '3.8';

    return {
      avgSla,
      total,
      baseCritical,
      baseModerate,
      baseMinor,
      delayMitigation: corridor === 'Janpath Corridor' ? '-18.2%' : '-14.8%',
    };
  }, [scaleFactor, severity, corridor]);

  const filteredArterials = useMemo(() => {
    if (corridor === 'All Corridors') return ARTERIAL_PERFORMANCE_ROWS;
    return ARTERIAL_PERFORMANCE_ROWS.filter((r) => r.corridor === corridor);
  }, [corridor]);

  const filteredBlackspots = useMemo(() => {
    if (corridor === 'All Corridors') return BLACKSPOT_CLUSTERS;
    const matches = BLACKSPOT_CLUSTERS.filter((b) => b.corridor === corridor);
    return matches.length > 0 ? matches : BLACKSPOT_CLUSTERS;
  }, [corridor]);

  const handleExportRaw = () => {
    if (exportState !== 'idle') return;
    setExportState('exporting');
    setTimeout(() => {
      const payload = {
        exportedAt: new Date().toISOString(),
        filters: { dateRange, corridor, shift, severity },
        kpis,
        weeklySeries: chartData,
        arterialPerformance: filteredArterials,
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `odisha-analytics-${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
      setExportState('idle');
      showToast('Analytics dataset exported (JSON)');
    }, 800);
  };

  const handleGenerateReport = () => {
    if (reportState !== 'idle') return;
    setReportState('compiling');
    setTimeout(() => {
      setReportState('ready');
      showToast(`Comprehensive report compiled for ${corridor}`);
      setTimeout(() => {
        setReportState('idle');
      }, 2600);
    }, 1000);
  };

  const handleDownloadDossier = (dossier) => {
    const content = `ODISHA ROAD INTELLIGENCE - OFFICIAL COMPLIANCE DOSSIER (SIMULATED)\nTitle: ${dossier.title}\nRecipient: ${dossier.recipient}\nFormat: ${dossier.format}\nVerification: ${dossier.hash}\n\nSummary:\n${dossier.summary}\n`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${dossier.id}-audit-summary.txt`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Downloaded ${dossier.title}`);
  };

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {toastMsg && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-space-sm px-space-md py-space-sm rounded-xl bg-surface-container-high/95 backdrop-blur-xl border border-primary/30 text-on-surface shadow-xl">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span className="font-body-sm text-body-sm">{toastMsg}</span>
        </div>
      )}

      {/* Preview Dossier Modal */}
      {previewDossier && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-space-md">
          <div className="w-full max-w-lg rounded-2xl bg-surface-container border border-outline-variant/40 p-space-lg shadow-2xl flex flex-col gap-space-md">
            <div className="flex items-start justify-between gap-space-sm">
              <div>
                <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase">
                  PKI Signed Dossier Preview
                </span>
                <h3 className="font-headline-md text-headline-md text-on-surface font-bold mt-1">
                  {previewDossier.title}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setPreviewDossier(null)}
                className="p-1 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-space-sm rounded-lg bg-surface-container-low font-telemetry-sm text-telemetry-sm text-on-surface-variant flex flex-col gap-1">
              <span>Recipient: {previewDossier.recipient}</span>
              <span>Format: {previewDossier.format}</span>
              <span className="text-secondary">{previewDossier.hash}</span>
            </div>
            <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
              {previewDossier.summary}
            </p>
            <div className="flex justify-end gap-space-sm">
              <button
                type="button"
                onClick={() => setPreviewDossier(null)}
                className="px-space-md py-space-xs rounded-lg bg-surface-container-high text-on-surface font-title-sm text-title-sm cursor-pointer"
              >
                Close
              </button>
              <button
                type="button"
                onClick={() => {
                  handleDownloadDossier(previewDossier);
                  setPreviewDossier(null);
                }}
                className="px-space-md py-space-xs rounded-lg bg-primary text-on-primary font-title-sm text-title-sm cursor-pointer flex items-center gap-1.5"
              >
                <Download className="w-4 h-4" />
                <span>Download</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Top Level Ribbon & Governance Header */}
      <div className="flex flex-col gap-space-md mb-space-lg pt-space-md">
        <div className="flex flex-wrap items-center justify-between gap-space-sm">
          <div className="flex items-center gap-space-xs flex-wrap">
            <span className="inline-flex items-center gap-1.5 px-space-sm py-0.5 rounded-full bg-surface-container-high text-primary font-badge-label text-badge-label tracking-widest uppercase shadow-sm">
              <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse" />
              URBAN TRAFFIC TELEMETRY &amp; INCIDENT AUDIT • MUNICIPAL GOVERNANCE SUITE
            </span>
            <span className="text-outline-variant font-telemetry-sm text-telemetry-sm">/</span>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
              Pilot Zone: Bhubaneswar Metro Node 01
            </span>
          </div>
          <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant bg-surface-container px-space-sm py-1 rounded-lg shadow-sm">
            <RefreshCw className="w-3.5 h-3.5 text-secondary" />
            <span>Auto-Sync: Mon 06:00 IST → Odisha Police HQ &amp; OSRTC</span>
          </div>
        </div>

        {/* Main Title & Narrative Description */}
        <div className="flex flex-col xl:flex-row xl:items-end justify-between gap-space-md">
          <div>
            <h1 className="font-display-lg text-headline-xl lg:text-display-lg text-on-surface tracking-tight font-bold">
              Analytics &amp; Incident Intelligence Reports
            </h1>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-4xl mt-1 leading-relaxed">
              Historical safety trend analysis, accident cluster heatmaps, AI detection accuracy audits, and 108/112 emergency response SLA tracking across the Bhubaneswar twin-city corridor network.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-space-sm shrink-0">
            <button
              type="button"
              onClick={handleExportRaw}
              className="flex items-center gap-space-xs px-space-md py-space-sm rounded-lg bg-surface-container-high hover:bg-surface-bright text-on-surface font-title-sm text-title-sm transition-all shadow-sm cursor-pointer"
            >
              <Database
                className={`w-4 h-4 text-primary ${exportState === 'exporting' ? 'animate-spin' : ''}`}
              />
              <span>
                {exportState === 'exporting' ? 'Exporting...' : 'Export Data (CSV / JSON)'}
              </span>
            </button>
            <button
              type="button"
              onClick={handleGenerateReport}
              className={`flex items-center gap-space-xs px-space-md py-space-sm rounded-lg bg-primary text-on-primary font-title-sm text-title-sm font-semibold hover:bg-primary-fixed-dim transition-all shadow-lg shadow-primary/20 cursor-pointer ${
                reportState === 'compiling' ? 'opacity-80' : ''
              }`}
            >
              {reportState === 'compiling' ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Compiling Dossier...</span>
                </>
              ) : reportState === 'ready' ? (
                <>
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Report Ready (PDF)</span>
                </>
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  <span>Generate Comprehensive Report</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Filter & Scope Controls Bar */}
        <div className="p-space-sm rounded-xl bg-surface-container/70 backdrop-blur-xl flex flex-wrap items-center justify-between gap-space-md shadow-sm">
          <div className="flex flex-wrap items-center gap-space-sm">
            {/* Date Selector Dropdown */}
            <div className="flex items-center gap-space-xs bg-surface-container-high px-space-sm py-space-xs rounded-lg shadow-sm">
              <Calendar className="w-4 h-4 text-primary shrink-0" />
              <select
                value={dateRange}
                onChange={(e) => setDateRange(e.target.value)}
                className="bg-transparent text-on-surface font-title-sm text-title-sm cursor-pointer focus:outline-none pr-space-xs"
              >
                {ANALYTICS_DATE_RANGES.map((opt) => (
                  <option key={opt} value={opt} className="bg-surface-container-high text-on-surface">
                    {opt}
                  </option>
                ))}
              </select>
            </div>

            {/* Corridor Filter Pills */}
            <div className="flex flex-wrap items-center gap-1 bg-surface-container-lowest p-1 rounded-lg">
              {ANALYTICS_CORRIDORS.map((item) => {
                const active = corridor === item;
                return (
                  <button
                    key={item}
                    type="button"
                    onClick={() => setCorridor(item)}
                    className={`px-space-sm py-1 rounded font-title-sm text-body-sm transition-colors cursor-pointer ${
                      active
                        ? 'bg-primary-container text-on-primary-container font-medium'
                        : 'text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high'
                    }`}
                  >
                    {item}
                  </button>
                );
              })}
            </div>

            {/* Shift Filter */}
            <div className="flex items-center gap-space-xs bg-surface-container-high px-space-sm py-space-xs rounded-lg shadow-sm">
              <Clock className="w-4 h-4 text-on-surface-variant shrink-0" />
              <select
                value={shift}
                onChange={(e) => setShift(e.target.value)}
                className="bg-transparent text-on-surface font-body-sm text-body-sm cursor-pointer focus:outline-none"
              >
                {ANALYTICS_SHIFTS.map((opt) => (
                  <option key={opt} value={opt} className="bg-surface-container-high text-on-surface">
                    {opt}
                  </option>
                ))}
              </select>
            </div>

            {/* Severity Filter */}
            <div className="flex items-center gap-space-xs bg-surface-container-high px-space-sm py-space-xs rounded-lg shadow-sm">
              <Filter className="w-4 h-4 text-tertiary shrink-0" />
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="bg-transparent text-on-surface font-body-sm text-body-sm cursor-pointer focus:outline-none"
              >
                {ANALYTICS_SEVERITIES.map((opt) => (
                  <option key={opt} value={opt} className="bg-surface-container-high text-on-surface">
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-space-sm text-on-surface-variant font-telemetry-sm text-telemetry-sm">
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-secondary" />
              <span>190 Edge Video Streams Analyzed</span>
            </span>
            <span className="text-outline-variant">|</span>
            <span className="text-secondary font-semibold">100% In-Spec Audit Status</span>
          </div>
        </div>
      </div>

      {/* KPI Cards Grid (4 Columns) */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-space-md mb-space-lg">
        {/* Card 1 */}
        <div className="p-space-md rounded-xl bg-surface-container/80 backdrop-blur-xl flex flex-col justify-between shadow-md relative overflow-hidden group hover:bg-surface-container transition-all">
          <div className="absolute -right-8 -top-8 w-24 h-24 rounded-full bg-secondary/10 blur-xl group-hover:bg-secondary/20 transition-all pointer-events-none" />
          <div>
            <div className="flex items-center justify-between mb-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm text-secondary uppercase tracking-wider font-semibold">
                GOLDEN HOUR RESPONSE SLA
              </span>
              <Ambulance className="w-5 h-5 text-secondary" />
            </div>
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg text-on-surface font-bold tracking-tight">
                {kpis.avgSla}
              </span>
              <span className="font-title-sm text-title-sm text-secondary">min</span>
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              Avg Verification-to-Dispatch SLA
            </span>
          </div>
          <div className="mt-space-md pt-space-xs flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-telemetry-sm font-telemetry-sm">
              <span className="text-secondary font-semibold flex items-center gap-0.5">
                <TrendingDown className="w-3.5 h-3.5" /> -42% vs 2025 Baseline
              </span>
              <span className="text-on-surface-variant">Target: &lt; 4.0 Min</span>
            </div>
            <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden">
              <div className="bg-secondary h-full rounded-full" style={{ width: '94.6%' }} />
            </div>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              94.6% within critical 4-min target window
            </span>
          </div>
        </div>

        {/* Card 2 */}
        <div className="p-space-md rounded-xl bg-surface-container/80 backdrop-blur-xl flex flex-col justify-between shadow-md relative overflow-hidden group hover:bg-surface-container transition-all">
          <div className="absolute -right-8 -top-8 w-24 h-24 rounded-full bg-primary/10 blur-xl group-hover:bg-primary/20 transition-all pointer-events-none" />
          <div>
            <div className="flex items-center justify-between mb-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase tracking-wider font-semibold">
                VERIFIED INCIDENT LOGS
              </span>
              <Activity className="w-5 h-5 text-primary" />
            </div>
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg text-on-surface font-bold tracking-tight">
                {kpis.total}
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                Filtered Scope
              </span>
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              {kpis.baseCritical} Critical • {kpis.baseModerate} Moderate • {kpis.baseMinor} Minor
            </span>
          </div>
          <div className="mt-space-md pt-space-xs flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-telemetry-sm font-telemetry-sm">
              <span className="text-primary font-semibold">89.4% AI-First Detected</span>
              <span className="text-on-surface-variant">10.6% 112 Call-In</span>
            </div>
            <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden flex">
              <div className="bg-primary h-full" style={{ width: '89.4%' }} />
              <div className="bg-outline-variant h-full" style={{ width: '10.6%' }} />
            </div>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              Autonomous alerts pre-date public emergency calls
            </span>
          </div>
        </div>

        {/* Card 3 */}
        <div className="p-space-md rounded-xl bg-surface-container/80 backdrop-blur-xl flex flex-col justify-between shadow-md relative overflow-hidden group hover:bg-surface-container transition-all">
          <div className="absolute -right-8 -top-8 w-24 h-24 rounded-full bg-secondary-container/10 blur-xl group-hover:bg-secondary-container/20 transition-all pointer-events-none" />
          <div>
            <div className="flex items-center justify-between mb-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm text-secondary-fixed uppercase tracking-wider font-semibold">
                CV ACCURACY &amp; PRECISION
              </span>
              <Brain className="w-5 h-5 text-secondary-fixed" />
            </div>
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg text-on-surface font-bold tracking-tight">
                96.2%
              </span>
              <span className="font-title-sm text-title-sm text-secondary-fixed">F1</span>
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              YOLOv8 + Spatial Vector Precision
            </span>
          </div>
          <div className="mt-space-md pt-space-xs flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-telemetry-sm font-telemetry-sm">
              <span className="text-secondary font-semibold">+2.1% Post TensorRT Opt</span>
              <span className="text-on-surface-variant">Recall: 97.4%</span>
            </div>
            <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden">
              <div className="bg-secondary-fixed h-full rounded-full" style={{ width: '96.2%' }} />
            </div>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              False Positive Rate suppressed to 1.8%
            </span>
          </div>
        </div>

        {/* Card 4 */}
        <div className="p-space-md rounded-xl bg-surface-container/80 backdrop-blur-xl flex flex-col justify-between shadow-md relative overflow-hidden group hover:bg-surface-container transition-all">
          <div className="absolute -right-8 -top-8 w-24 h-24 rounded-full bg-tertiary/10 blur-xl group-hover:bg-tertiary/20 transition-all pointer-events-none" />
          <div>
            <div className="flex items-center justify-between mb-space-xs">
              <span className="font-telemetry-sm text-telemetry-sm text-tertiary uppercase tracking-wider font-semibold">
                PEAK DELAY MITIGATION
              </span>
              <Leaf className="w-5 h-5 text-tertiary" />
            </div>
            <div className="flex items-baseline gap-space-xs">
              <span className="font-telemetry-lg text-display-lg text-on-surface font-bold tracking-tight">
                {kpis.delayMitigation}
              </span>
              <span className="font-title-sm text-title-sm text-tertiary">delay</span>
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              ~18,400 Vehicle-Hours Saved / Wk
            </span>
          </div>
          <div className="mt-space-md pt-space-xs flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-telemetry-sm font-telemetry-sm">
              <span className="text-tertiary font-semibold">4.2 Tons CO² Avoided</span>
              <span className="text-on-surface-variant">Bhubaneswar Grid</span>
            </div>
            <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden">
              <div className="bg-tertiary h-full rounded-full" style={{ width: '78%' }} />
            </div>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              Adaptive retiming active on 42 junctions
            </span>
          </div>
        </div>
      </div>

      {/* Center Main Analytics Grid: 7fr / 5fr */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-space-lg mb-space-lg">
        {/* LEFT COLUMN (7 Cols) */}
        <div className="xl:col-span-7 flex flex-col gap-space-lg">
          {/* Chart 1: Recharts ComposedChart */}
          <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md">
            <div className="flex flex-wrap items-center justify-between gap-space-sm">
              <div>
                <div className="flex items-center gap-space-xs">
                  <span className="h-2 w-2 rounded-full bg-primary" />
                  <h2 className="font-headline-md text-headline-md text-on-surface font-bold">
                    Weekly Incident Severity vs. Emergency Dispatch SLA
                  </h2>
                </div>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Correlating crash counts with 108 CAD ambulance dispatch speeds over the selected reporting window
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-space-sm font-telemetry-sm text-telemetry-sm">
                <span className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-error" /> Critical (P1)
                </span>
                <span className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-tertiary" /> Moderate (P2)
                </span>
                <span className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-secondary" /> Minor (P3)
                </span>
                <span className="flex items-center gap-1 text-primary">
                  <span className="h-0.5 w-3 bg-primary inline-block" /> Dispatch SLA (Min)
                </span>
              </div>
            </div>

            <div className="w-full h-72 relative bg-surface-container-lowest/50 rounded-lg p-space-sm flex flex-col">
              <div className="self-center mb-1 bg-surface-container-high/90 backdrop-blur-md px-space-sm py-1 rounded-md shadow-md flex items-center gap-1 text-telemetry-sm font-telemetry-sm">
                <Zap className="w-3.5 h-3.5 text-primary" />
                <span className="text-on-surface">12 Nov: Green Wave Active (NH-16)</span>
              </div>
              <div className="flex-1 min-h-0">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                    <CartesianGrid stroke="#3d494c" strokeDasharray="3 3" strokeOpacity={0.3} />
                    <XAxis
                      dataKey="week"
                      tick={{ fill: '#bcc9cd', fontSize: 11, fontFamily: 'JetBrains Mono' }}
                      axisLine={{ stroke: '#3d494c' }}
                      tickLine={false}
                    />
                    <YAxis
                      yAxisId="left"
                      tick={{ fill: '#bcc9cd', fontSize: 11, fontFamily: 'JetBrains Mono' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <YAxis
                      yAxisId="right"
                      orientation="right"
                      domain={[0, 7]}
                      tick={{ fill: '#4cd7f5', fontSize: 11, fontFamily: 'JetBrains Mono' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip content={<CustomAnalyticsTooltip />} />
                    <ReferenceLine
                      yAxisId="left"
                      x="W2: Nov 08-14"
                      stroke="#4cd7f5"
                      strokeDasharray="4 4"
                      strokeOpacity={0.5}
                    />
                    <Bar yAxisId="left" dataKey="minor" name="Minor (P3)" stackId="a" fill="#4fdbc8" barSize={22} />
                    <Bar yAxisId="left" dataKey="moderate" name="Moderate (P2)" stackId="a" fill="#ffb955" barSize={22} />
                    <Bar yAxisId="left" dataKey="critical" name="Critical (P1)" stackId="a" fill="#ffb4ab" radius={[3, 3, 0, 0]} barSize={22} />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="sla"
                      name="Dispatch SLA"
                      stroke="#4cd7f5"
                      strokeWidth={3}
                      dot={{ r: 4.5, fill: '#091422', stroke: '#4cd7f5', strokeWidth: 2.5 }}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Chart 2: Arterial Performance Table */}
          <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md">
            <div className="flex flex-wrap items-center justify-between gap-space-sm">
              <div>
                <h2 className="font-headline-md text-headline-md text-on-surface font-bold">
                  Arterial Performance &amp; Congestion Index
                </h2>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  Telemetry velocity benchmarks and incident densities across {filteredArterials.length} surveyed urban segments
                </p>
              </div>
              <span className="px-space-sm py-1 bg-surface-container-high rounded text-telemetry-sm font-telemetry-sm text-primary">
                Aggregated VMT: 1.2M km
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left font-body-sm text-body-sm">
                <thead>
                  <tr className="bg-surface-container-lowest/80 text-on-surface-variant font-telemetry-sm text-telemetry-sm uppercase tracking-wider">
                    <th className="py-space-sm px-space-md rounded-l-lg">Corridor &amp; Sub-Zone</th>
                    <th className="py-space-sm px-space-sm">Avg Speed</th>
                    <th className="py-space-sm px-space-sm">Velocity Delta</th>
                    <th className="py-space-sm px-space-sm">Delay Index</th>
                    <th className="py-space-sm px-space-sm">Incidents</th>
                    <th className="py-space-sm px-space-md rounded-r-lg text-right">Flow Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-container-high">
                  {filteredArterials.map((row) => {
                    const dotClass =
                      row.dotColor === 'error'
                        ? 'bg-error'
                        : row.dotColor === 'tertiary'
                        ? 'bg-tertiary'
                        : 'bg-primary';
                    const indexClass =
                      row.dotColor === 'error'
                        ? 'text-error'
                        : row.dotColor === 'tertiary'
                        ? 'text-tertiary'
                        : 'text-primary';
                    const statusBadge =
                      row.status === 'CHOKEPOINT'
                        ? 'bg-error-container text-on-error'
                        : row.status === 'MODERATE'
                        ? 'bg-tertiary/20 text-tertiary'
                        : 'bg-primary-container text-on-primary';

                    return (
                      <tr key={row.segment} className="hover:bg-surface-container-high/40 transition-colors">
                        <td className="py-space-sm px-space-md font-medium text-on-surface">
                          <div className="flex items-center gap-space-xs">
                            <span className={`h-2 w-2 rounded-full ${dotClass}`} />
                            <span>{row.segment}</span>
                          </div>
                        </td>
                        <td className="py-space-sm px-space-sm font-telemetry-sm text-telemetry-sm font-semibold">
                          {row.avgSpeed}
                        </td>
                        <td className="py-space-sm px-space-sm font-telemetry-sm text-telemetry-sm text-secondary">
                          {row.velocityDelta}
                        </td>
                        <td className={`py-space-sm px-space-sm font-telemetry-sm text-telemetry-sm font-bold ${indexClass}`}>
                          {row.delayIndex}
                        </td>
                        <td className="py-space-sm px-space-sm font-telemetry-sm text-telemetry-sm">
                          {Math.max(1, Math.round(row.incidents * (DATE_MULTIPLIER[dateRange] ?? 1)))}
                        </td>
                        <td className="py-space-sm px-space-md text-right">
                          <span className={`px-space-xs py-0.5 rounded font-badge-label text-badge-label ${statusBadge}`}>
                            {row.status}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN (5 Cols) */}
        <div className="xl:col-span-5 flex flex-col gap-space-lg">
          {/* Card A: AI Diagnostics & Edge Health */}
          <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <Cpu className="w-5 h-5 text-primary" />
                <h2 className="font-headline-md text-headline-md text-on-surface font-bold">
                  AI Diagnostics &amp; Edge Health
                </h2>
              </div>
              <span className="px-space-sm py-0.5 rounded-full bg-secondary-container/20 text-secondary font-telemetry-sm text-telemetry-sm">
                YOLOv8-Traffic-v4
              </span>
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Statistical validation from 142 collision inferences evaluated across 190 high-definition road cameras.
            </p>
            <div className="grid grid-cols-2 gap-space-sm">
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-secondary font-medium">
                  True Positives (TP)
                </span>
                <span className="font-telemetry-lg text-telemetry-lg text-on-surface font-bold mt-1">
                  138
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Accidents verified valid
                </span>
              </div>
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-tertiary font-medium">
                  False Positives (FP)
                </span>
                <span className="font-telemetry-lg text-telemetry-lg text-on-surface font-bold mt-1">
                  4
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Water / shadow reflections
                </span>
              </div>
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-primary font-medium">
                  False Negatives (FN)
                </span>
                <span className="font-telemetry-lg text-telemetry-lg text-secondary font-bold mt-1">
                  0
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Zero missed critical crashes
                </span>
              </div>
              <div className="p-space-sm rounded-lg bg-surface-container-high/60 flex flex-col">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant font-medium">
                  Model Drift Index
                </span>
                <span className="font-telemetry-lg text-telemetry-lg text-on-surface font-bold mt-1">
                  0.04
                </span>
                <span className="font-body-sm text-body-sm text-secondary mt-0.5">
                  Stable • No retrain required
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between p-space-sm rounded-lg bg-surface-container-lowest/80 text-telemetry-sm font-telemetry-sm">
              <span className="text-on-surface-variant">Camera Hardware Uptime:</span>
              <span className="text-secondary font-bold">99.4% (189/190 Nodes Active)</span>
            </div>
          </div>

          {/* Card B: Accident Blackspot Clusters */}
          <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <AlertTriangle className="w-5 h-5 text-error" />
                <h2 className="font-headline-md text-headline-md text-on-surface font-bold">
                  Accident Blackspot Clusters
                </h2>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-error font-semibold">
                Priority 1 Focus
              </span>
            </div>
            <div className="flex flex-col gap-space-sm">
              {filteredBlackspots.map((cluster) => {
                const badgeClass =
                  cluster.badgeTone === 'error'
                    ? 'bg-error-container text-on-error'
                    : cluster.badgeTone === 'tertiary'
                    ? 'bg-tertiary-container text-on-tertiary-container'
                    : 'bg-surface-container-highest text-on-surface';
                return (
                  <div
                    key={cluster.id}
                    className="p-space-sm rounded-lg bg-surface-container-high/50 flex flex-col gap-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-title-sm text-title-sm text-on-surface font-semibold">
                        {cluster.title}
                      </span>
                      <span
                        className={`px-space-xs py-0.5 rounded font-telemetry-sm text-telemetry-sm font-bold ${badgeClass}`}
                      >
                        {cluster.count}
                      </span>
                    </div>
                    <p className="font-body-sm text-body-sm text-on-surface-variant">
                      {cluster.description}
                    </p>
                  </div>
                );
              })}
            </div>
            <div className="p-space-sm rounded-lg bg-primary-container/15 flex items-start gap-space-xs">
              <Hammer className="w-4 h-4 text-primary shrink-0 mt-0.5" />
              <div className="flex flex-col">
                <span className="font-title-sm text-title-sm text-primary font-semibold">
                  Civil Engineering Action Recommendation
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Submit recommendation to NHAI &amp; BMC: Adjust signal split +12s at Rasulgarh and deploy dual transverse rumblestrips on Khandagiri descent.
                </span>
              </div>
            </div>
          </div>

          {/* Card C: Golden Hour SLA Tiers */}
          <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-space-xs">
                <Gauge className="w-5 h-5 text-secondary" />
                <h2 className="font-headline-md text-headline-md text-on-surface font-bold">
                  Golden Hour SLA Tiers
                </h2>
              </div>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                Target: &lt;5m
              </span>
            </div>
            <div className="flex flex-col gap-space-sm">
              {SLA_TIERS.map((tier) => (
                <div key={tier.label}>
                  <div className="flex justify-between font-telemetry-sm text-telemetry-sm mb-1">
                    <span className={`${tier.textClass} font-semibold`}>{tier.label}</span>
                    <span className="text-on-surface font-bold">{tier.value}</span>
                  </div>
                  <div className="w-full bg-surface-container-highest rounded-full h-2 overflow-hidden">
                    <div
                      className={`${tier.colorClass} h-full rounded-full`}
                      style={{ width: `${tier.percent}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <span className="font-body-sm text-body-sm text-on-surface-variant text-right">
              Total SLA Adherence: <span className="text-secondary font-bold">95.0%</span> across 142 dispatch events
            </span>
          </div>
        </div>
      </div>

      {/* Bottom Section: Official Scheduled Reports & Export Registry */}
      <div className="p-space-lg rounded-xl bg-surface-container/80 backdrop-blur-xl shadow-md flex flex-col gap-space-md mb-space-lg">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-space-sm">
          <div>
            <h2 className="font-headline-lg text-headline-lg text-on-surface font-bold tracking-tight">
              Official Departmental Dossiers &amp; Compliance Registry
            </h2>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Cryptographically sealed regulatory reports generated for state governance, transport audits, and public health ministries
            </p>
          </div>
          <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <ShieldCheck className="w-4 h-4 text-secondary" />
            <span>All records signed via Odisha State PKI Infrastructure</span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-body-sm text-body-sm">
            <thead>
              <tr className="bg-surface-container-lowest/80 text-on-surface-variant font-telemetry-sm text-telemetry-sm uppercase tracking-wider">
                <th className="py-space-sm px-space-md rounded-l-lg">Report Document Title</th>
                <th className="py-space-sm px-space-sm">Format &amp; Size</th>
                <th className="py-space-sm px-space-sm">Designated Recipient</th>
                <th className="py-space-sm px-space-sm">Status &amp; Seal</th>
                <th className="py-space-sm px-space-sm">Audit Verification Hash</th>
                <th className="py-space-sm px-space-md rounded-r-lg text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-container-high">
              {COMPLIANCE_DOSSIERS.map((dossier) => (
                <tr key={dossier.id} className="hover:bg-surface-container-high/40 transition-colors">
                  <td className="py-space-md px-space-md font-medium text-on-surface">
                    <div className="flex items-center gap-space-sm">
                      {dossier.iconType === 'pdf' ? (
                        <FileText className="w-5 h-5 text-error shrink-0" />
                      ) : dossier.iconType === 'doc' ? (
                        <FileText className="w-5 h-5 text-primary shrink-0" />
                      ) : (
                        <FileCode2 className="w-5 h-5 text-secondary shrink-0" />
                      )}
                      <div>
                        <div className="font-title-sm text-title-sm text-on-surface font-semibold">
                          {dossier.title}
                        </div>
                        <div className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                          {dossier.subtitle}
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="py-space-md px-space-sm">
                    <span className="px-space-xs py-0.5 rounded bg-surface-container-high text-on-surface font-telemetry-sm text-telemetry-sm font-semibold">
                      {dossier.format}
                    </span>
                  </td>
                  <td className="py-space-md px-space-sm text-on-surface">{dossier.recipient}</td>
                  <td className="py-space-md px-space-sm">
                    <span className="inline-flex items-center gap-1 px-space-xs py-0.5 rounded bg-secondary-container/20 text-secondary font-telemetry-sm text-telemetry-sm font-semibold">
                      <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
                      {dossier.status}
                    </span>
                  </td>
                  <td className="py-space-md px-space-sm font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                    {dossier.hash}
                  </td>
                  <td className="py-space-md px-space-md text-right">
                    <div className="flex items-center justify-end gap-space-xs">
                      <button
                        type="button"
                        onClick={() => setPreviewDossier(dossier)}
                        className="p-space-xs text-on-surface-variant hover:text-primary transition-colors cursor-pointer"
                        title="View Preview"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDownloadDossier(dossier)}
                        className="p-space-xs text-on-surface-variant hover:text-secondary transition-colors cursor-pointer"
                        title="Download Dossier"
                      >
                        <Download className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Ethical & Demonstration Safeguards Banner */}
      <div className="p-space-md rounded-xl bg-surface-container-high/60 backdrop-blur-md flex flex-col md:flex-row items-start md:items-center justify-between gap-space-md shadow-sm">
        <div className="flex items-center gap-space-sm">
          <Info className="w-5 h-5 text-primary shrink-0" />
          <div className="flex flex-col">
            <span className="font-title-sm text-title-sm text-on-surface font-semibold">
              DEMO SIMULATION ACTIVE • Analytical Audit Aggregation
            </span>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              Analytics data aggregated from synthetic edge camera telemetry and simulated 108/112 CAD hand-off events for national hackathon demonstration.
            </span>
          </div>
        </div>
        <div className="flex items-center gap-space-sm font-telemetry-sm text-telemetry-sm text-on-surface-variant shrink-0">
          <span>
            Pipeline: <strong className="text-primary">ClickHouse + DuckDB</strong>
          </span>
          <span>•</span>
          <span>
            Refresh Interval: <strong className="text-on-surface">5 min</strong>
          </span>
          <span>•</span>
          <span className="px-space-xs py-0.5 rounded bg-surface-container text-secondary">
            v4.2.0-ST
          </span>
        </div>
      </div>
    </div>
  );
}
