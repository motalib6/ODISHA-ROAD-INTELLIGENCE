import React, { useState } from 'react';
import {
  Brain,
  CheckCircle2,
  Cpu,
  Fingerprint,
  History,
  Info,
  KeyRound,
  Network,
  ReceiptText,
  RefreshCw,
  Save,
  ShieldCheck,
  ShieldAlert,
  SlidersHorizontal,
  UserCheck,
  UserPlus,
  Siren,
} from 'lucide-react';
import {
  DEFAULT_SETTINGS_CONFIG,
  INITIAL_AUDIT_LOGS,
  RBAC_OPERATORS,
  SETTINGS_TABS,
} from '../data/mockAdminData';
import { integrationStatus } from '../config';

const formatLogTimestamp = () => {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(
    now.getHours()
  )}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
};

const TAB_ICONS = {
  ai: SlidersHorizontal,
  cad: Siren,
  gis: Network,
  rbac: UserCheck,
  audit: Fingerprint,
};

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState('ai');
  const [config, setConfig] = useState(DEFAULT_SETTINGS_CONFIG);
  const [operators, setOperators] = useState(RBAC_OPERATORS);
  const [auditLogs, setAuditLogs] = useState(INITIAL_AUDIT_LOGS);

  const [saveState, setSaveState] = useState('idle'); // idle | saving | saved
  const [diagState, setDiagState] = useState('idle'); // idle | running | healthy
  const [pingState, setPingState] = useState('idle'); // idle | pinging | ok
  const [showInviteForm, setShowInviteForm] = useState(false);
  const [inviteName, setInviteName] = useState('');
  const [inviteRole, setInviteRole] = useState('Traffic Systems Eng • Level 2');
  const [toastMsg, setToastMsg] = useState(null);

  const showToast = (msg) => {
    setToastMsg(msg);
    setTimeout(() => {
      setToastMsg((prev) => (prev === msg ? null : prev));
    }, 3000);
  };

  const appendAudit = (event, state = 'Committed', stateTone = 'primary') => {
    const randomHash = `${Math.random().toString(16).slice(2, 8)}...${Math.random()
      .toString(16)
      .slice(2, 8)}`;
    setAuditLogs((prev) => [
      {
        id: `aud-${Date.now()}`,
        timestamp: formatLogTimestamp(),
        event,
        identity: 'Rajesh S.',
        identityTone: 'secondary',
        hash: randomHash,
        state,
        stateTone,
      },
      ...prev,
    ]);
  };

  const handleSave = () => {
    if (saveState !== 'idle') return;
    setSaveState('saving');
    setTimeout(() => {
      setSaveState('saved');
      appendAudit(
        `System Settings Saved (Conf: ${config.collisionConfidence}%, Radius: ${config.debrisRadius}m, SLA: ${config.goldenHourSla}m)`,
        'Committed',
        'secondary'
      );
      showToast('System configuration saved & committed to PKI ledger');
      setTimeout(() => setSaveState('idle'), 2000);
    }, 700);
  };

  const handleRollback = () => {
    setConfig(DEFAULT_SETTINGS_CONFIG);
    appendAudit(
      'Rolled back configuration to Monsoon & Night Glare Baseline Preset',
      'Verified',
      'primary'
    );
    showToast('Configuration rolled back to baseline preset');
  };

  const handleSelfDiagnostic = () => {
    if (diagState !== 'idle') return;
    setDiagState('running');
    setTimeout(() => {
      setDiagState('healthy');
      appendAudit('Fleet Self-Diagnostic Completed (190/190 Jetson Nodes Healthy)', 'Signed', 'secondary');
      showToast('Self-diagnostic passed: All 190 edge nodes healthy');
      setTimeout(() => setDiagState('idle'), 2500);
    }, 1200);
  };

  const handlePing = () => {
    if (pingState !== 'idle') return;
    setPingState('pinging');
    setTimeout(() => {
      setPingState('ok');
      setTimeout(() => setPingState('idle'), 1500);
    }, 400);
  };

  const handleInviteOperator = (e) => {
    e.preventDefault();
    const trimmed = inviteName.trim();
    if (!trimmed) return;
    const initials = trimmed
      .split(' ')
      .map((w) => w[0])
      .join('')
      .slice(0, 2)
      .toUpperCase();
    setOperators((prev) => [
      ...prev,
      {
        initials,
        name: trimmed,
        isSelf: false,
        role: inviteRole,
        status: 'Invited',
        tone: 'tertiary',
        avatarBg: 'bg-primary/15 text-primary',
      },
    ]);
    appendAudit(`RBAC Operator Invited: ${trimmed} (${inviteRole})`, 'Committed', 'primary');
    setInviteName('');
    setShowInviteForm(false);
    showToast(`Invited ${trimmed} to Command Center RBAC`);
  };

  const updateConfig = (key, value) => {
    setConfig((prev) => ({ ...prev, [key]: value }));
  };

  const showAiColumn = activeTab === 'ai' || activeTab === 'gis';
  const showCadColumn = activeTab === 'ai' || activeTab === 'cad';
  const showRbacColumn = activeTab === 'ai' || activeTab === 'rbac';
  const showAuditSection = activeTab === 'ai' || activeTab === 'audit';

  return (
    <div className="flex flex-col w-full pb-space-xl">
      {toastMsg && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-space-sm px-space-md py-space-sm rounded-xl bg-surface-container-high/95 backdrop-blur-xl border border-primary/30 text-on-surface shadow-xl">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span className="font-body-sm text-body-sm">{toastMsg}</span>
        </div>
      )}

      {/* Sub-Header / Admin Meta Block */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-space-md py-space-md">
        <div className="flex flex-col gap-space-xs">
          <div className="flex items-center gap-space-xs flex-wrap">
            <span className="inline-flex items-center px-space-xs py-0.5 rounded bg-primary-container/20 text-primary font-telemetry-sm text-telemetry-sm uppercase tracking-wider">
              Node: BBSR-ADM-01
            </span>
            <span className="text-outline-variant font-telemetry-sm text-telemetry-sm">•</span>
            <span className="text-on-surface-variant font-telemetry-sm text-telemetry-sm uppercase tracking-widest">
              System Administration &amp; Telemetry Governance
            </span>
            <span className="text-outline-variant font-telemetry-sm text-telemetry-sm">•</span>
            <span className="flex items-center gap-1 font-telemetry-sm text-telemetry-sm text-secondary">
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-secondary animate-pulse" />
              ENCRYPTED TLS 1.3
            </span>
          </div>
          <h1 className="font-headline-xl text-headline-xl text-on-surface tracking-tight">
            System Settings &amp; Infrastructure Administration
          </h1>
          <p className="font-body-md text-body-md text-on-surface-variant max-w-4xl">
            Manage edge AI inference thresholds, CCTV stream feeds, 108/112 CAD gateway endpoints, user role-based permissions, and cryptographic audit logs across the Odisha Road Command ecosystem.
          </p>
        </div>

        {/* Quick Action Button Cluster */}
        <div className="flex flex-wrap items-center gap-space-sm self-start lg:self-center shrink-0">
          <button
            type="button"
            onClick={handleRollback}
            className="px-space-md py-space-xs rounded-lg bg-surface-container-high hover:bg-surface-bright text-on-surface font-title-sm text-title-sm flex items-center gap-space-xs transition-all shadow-sm cursor-pointer"
          >
            <History className="w-4 h-4 text-on-surface-variant" />
            <span>Rollback to Preset</span>
          </button>
          <button
            type="button"
            onClick={handleSelfDiagnostic}
            className="px-space-md py-space-xs rounded-lg bg-surface-container-high hover:bg-surface-bright text-secondary font-title-sm text-title-sm flex items-center gap-space-xs transition-all shadow-sm cursor-pointer"
          >
            {diagState === 'running' ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin text-secondary" />
                <span>Verifying Nodes...</span>
              </>
            ) : diagState === 'healthy' ? (
              <>
                <CheckCircle2 className="w-4 h-4 text-secondary" />
                <span>All 190 Nodes Healthy</span>
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4 text-secondary" />
                <span>Run Self-Diagnostic</span>
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleSave}
            className="px-space-md py-space-xs rounded-lg bg-primary hover:bg-surface-tint text-on-primary font-headline-md text-headline-md flex items-center gap-space-xs transition-all shadow-md shadow-primary/20 cursor-pointer"
          >
            {saveState === 'saving' ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Saving...</span>
              </>
            ) : saveState === 'saved' ? (
              <>
                <CheckCircle2 className="w-4 h-4" />
                <span>Saved Successfully</span>
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                <span>Save System Changes</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Top System Health & Fleet Governance Strip (4 Metric Glass Cards) */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-space-md my-space-sm">
        <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl flex flex-col justify-between shadow-sm relative overflow-hidden group hover:bg-surface-container-high/60 transition-all">
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
              Edge Cluster Fleet
            </span>
            <Cpu className="w-5 h-5 p-0.5 rounded bg-secondary/10 text-secondary" />
          </div>
          <div className="my-space-xs">
            <div className="font-telemetry-lg text-telemetry-lg text-on-surface font-bold tracking-tight flex items-baseline gap-2">
              <span>190 / 190</span>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary font-medium">
                99.8% Uptime
              </span>
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
              Jetson Orin Nano fleet online
            </p>
          </div>
          <div className="flex items-center justify-between pt-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>
              Avg Latency: <span className="text-primary font-medium">16.4ms</span>
            </span>
            <span className="text-secondary font-medium flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-secondary" /> 0 Failures
            </span>
          </div>
        </div>

        <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl flex flex-col justify-between shadow-sm relative overflow-hidden group hover:bg-surface-container-high/60 transition-all">
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
              Active Inference Model
            </span>
            <Brain className="w-5 h-5 p-0.5 rounded bg-primary/10 text-primary" />
          </div>
          <div className="my-space-xs">
            <div className="font-telemetry-lg text-telemetry-lg text-primary font-bold tracking-tight">
              v4.2-TensorRT
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
              YOLOv8x + ByteTrack + LSTM-GNN
            </p>
          </div>
          <div className="flex items-center justify-between pt-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>INT8 Precision Mode</span>
            <span className="text-secondary font-medium">FP Rate: 1.8%</span>
          </div>
        </div>

        <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl flex flex-col justify-between shadow-sm relative overflow-hidden group hover:bg-surface-container-high/60 transition-all">
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
              CAD Gateway Dispatch
            </span>
            <Siren className="w-5 h-5 p-0.5 rounded bg-secondary-container/20 text-secondary-fixed" />
          </div>
          <div className="my-space-xs">
            <div className="font-telemetry-lg text-telemetry-lg text-secondary-fixed font-bold tracking-tight truncate">
              TLS 1.3 ACTIVE
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
              108 / 112 CAD Interlink Connected
            </p>
          </div>
          <div className="flex items-center justify-between pt-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>
              Roundtrip Ping: <span className="text-on-surface font-medium">12ms</span>
            </span>
            <span className="text-secondary font-medium">0 Loss</span>
          </div>
        </div>

        <div className="p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl flex flex-col justify-between shadow-sm relative overflow-hidden group hover:bg-surface-container-high/60 transition-all">
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase tracking-wider">
              Governance Compliance
            </span>
            <ShieldCheck className="w-5 h-5 p-0.5 rounded bg-tertiary-container/30 text-tertiary" />
          </div>
          <div className="my-space-xs">
            <div className="font-telemetry-lg text-telemetry-lg text-tertiary font-bold tracking-tight">
              LEVEL 3 ADMIN
            </div>
            <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
              MFA Enforced • SHA-256 PKI Valid
            </p>
          </div>
          <div className="flex items-center justify-between pt-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            <span>Cert: Odisha State PKI</span>
            <span className="text-tertiary font-medium">Audit in 30d</span>
          </div>
        </div>
      </div>

      {/* Configuration Deck Navigation Pills */}
      <div className="flex items-center gap-space-xs overflow-x-auto flex-nowrap [&>*]:shrink-0 py-space-sm mt-space-xs max-w-full">
        {SETTINGS_TABS.map((tab) => {
          const Icon = TAB_ICONS[tab.id] || SlidersHorizontal;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`px-space-md py-space-xs rounded-lg flex items-center gap-space-xs whitespace-nowrap transition-colors cursor-pointer ${
                isActive
                  ? 'bg-primary-container text-on-primary-container font-headline-md text-headline-md shadow-sm'
                  : 'bg-surface-container hover:bg-surface-container-high text-on-surface-variant hover:text-on-surface font-body-md text-body-md'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Multi-Column Operational Grid */}
      {(showAiColumn || showCadColumn || showRbacColumn) && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-md mt-space-sm">
          {/* Column 1: AI Model Sensitivity & GIS Topology */}
          {showAiColumn && (
            <div
              className={`${
                activeTab === 'ai' ? 'lg:col-span-4' : 'lg:col-span-12'
              } flex flex-col gap-space-md p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-sm`}
            >
              <div className="flex items-center justify-between pb-space-xs">
                <div className="flex items-center gap-space-xs">
                  <SlidersHorizontal className="w-5 h-5 p-0.5 rounded bg-primary/10 text-primary" />
                  <span className="font-headline-md text-headline-md text-on-surface">
                    {activeTab === 'gis'
                      ? 'GIS Map & Sensor Topology'
                      : 'AI Inference Thresholds'}
                  </span>
                </div>
                <span className="px-space-xs py-0.5 rounded bg-surface-container-high text-primary font-telemetry-sm text-telemetry-sm">
                  AUTO-VERIFY
                </span>
              </div>

              {activeTab === 'gis' ? (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-space-md">
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex items-center justify-between">
                      <span className="font-title-sm text-title-sm text-on-surface">
                        GIS Cluster Radius
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-primary font-bold">
                        {config.gisClusterRadius}m
                      </span>
                    </div>
                    <input
                      type="range"
                      min="100"
                      max="500"
                      step="25"
                      value={config.gisClusterRadius}
                      onChange={(e) =>
                        updateConfig('gisClusterRadius', Number(e.target.value))
                      }
                      className="w-full h-1.5 bg-surface-container-highest rounded-lg appearance-none cursor-pointer accent-primary mt-space-xs"
                    />
                  </div>
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex items-center justify-between">
                      <span className="font-title-sm text-title-sm text-on-surface">
                        Sensor Telemetry Rate
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-secondary font-bold">
                        {config.sensorPollingHz} Hz
                      </span>
                    </div>
                    <input
                      type="range"
                      min="1"
                      max="30"
                      value={config.sensorPollingHz}
                      onChange={(e) =>
                        updateConfig('sensorPollingHz', Number(e.target.value))
                      }
                      className="w-full h-1.5 bg-surface-container-highest rounded-lg appearance-none cursor-pointer accent-secondary mt-space-xs"
                    />
                  </div>
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex items-center justify-between">
                      <span className="font-title-sm text-title-sm text-on-surface">
                        RTSP Pre-Event Ring Buffer
                      </span>
                      <span className="font-telemetry-md text-telemetry-md text-tertiary font-bold">
                        {config.rtspBufferSeconds}s
                      </span>
                    </div>
                    <input
                      type="range"
                      min="5"
                      max="60"
                      step="5"
                      value={config.rtspBufferSeconds}
                      onChange={(e) =>
                        updateConfig('rtspBufferSeconds', Number(e.target.value))
                      }
                      className="w-full h-1.5 bg-surface-container-highest rounded-lg appearance-none cursor-pointer accent-tertiary mt-space-xs"
                    />
                  </div>
                </div>
              ) : (
                <>
                  {/* Control 1: Collision Detection Slider */}
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex items-center justify-between">
                      <label
                        className="font-title-sm text-title-sm text-on-surface"
                        htmlFor="slider-collision"
                      >
                        Collision Trigger Confidence (Monsoon Mode Active)
                      </label>
                      <span className="font-telemetry-md text-telemetry-md text-primary font-bold">
                        {config.collisionConfidence}%
                      </span>
                    </div>
                    <p className="font-body-sm text-body-sm text-on-surface-variant">
                      Minimum automated consensus threshold before marking incident severity as High/Critical.
                    </p>
                    <input
                      id="slider-collision"
                      type="range"
                      min="50"
                      max="99"
                      value={config.collisionConfidence}
                      onChange={(e) =>
                        updateConfig('collisionConfidence', Number(e.target.value))
                      }
                      className="w-full h-1.5 bg-surface-container-highest rounded-lg appearance-none cursor-pointer accent-primary mt-space-xs"
                    />
                    <div className="flex justify-between font-telemetry-sm text-telemetry-sm text-on-surface-variant px-0.5">
                      <span>50% (High Recall)</span>
                      <span>88% (Baseline)</span>
                      <span>99% (Strict)</span>
                    </div>
                  </div>

                  {/* Control 2: Debris & Spill Trigger */}
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex items-center justify-between">
                      <label
                        className="font-title-sm text-title-sm text-on-surface"
                        htmlFor="input-debris"
                      >
                        Debris &amp; Spill Detection Radius
                      </label>
                      <span className="font-telemetry-md text-telemetry-md text-secondary font-bold">
                        {Number(config.debrisRadius).toFixed(1)} m
                      </span>
                    </div>
                    <p className="font-body-sm text-body-sm text-on-surface-variant">
                      Corridor bounding area expansion when static road obstructions or fluid slicks are segmented.
                    </p>
                    <div className="flex items-center gap-space-sm mt-space-xs">
                      <input
                        id="input-debris"
                        type="number"
                        step="0.5"
                        min="2"
                        max="50"
                        value={config.debrisRadius}
                        onChange={(e) =>
                          updateConfig('debrisRadius', Number(e.target.value) || 0)
                        }
                        className="w-24 px-space-sm py-space-xs rounded bg-surface-container text-on-surface font-telemetry-md text-telemetry-md focus:outline-none"
                      />
                      <span className="font-body-sm text-body-sm text-on-surface-variant">
                        Radial buffer meters
                      </span>
                    </div>
                  </div>

                  {/* Control 3: Rain & Glare Dynamic Filter */}
                  <div className="flex items-center justify-between p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex flex-col pr-space-sm">
                      <span className="font-title-sm text-title-sm text-on-surface">
                        Rain &amp; Glare Dynamic Filter
                      </span>
                      <span className="font-body-sm text-body-sm text-on-surface-variant">
                        Auto-boost infrared gamma and edge contrast in monsoon or coastal fog.
                      </span>
                    </div>
                    <label className="relative inline-flex items-center cursor-pointer shrink-0">
                      <input
                        type="checkbox"
                        checked={config.rainGlareFilter}
                        onChange={(e) =>
                          updateConfig('rainGlareFilter', e.target.checked)
                        }
                        className="sr-only peer"
                      />
                      <div className="w-11 h-6 bg-surface-container-highest rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-on-surface after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-secondary" />
                    </label>
                  </div>

                  {/* Control 4: Congestion Horizon Dropdown */}
                  <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                    <label className="font-title-sm text-title-sm text-on-surface">
                      Congestion Forecasting Horizon
                    </label>
                    <p className="font-body-sm text-body-sm text-on-surface-variant">
                      LSTM-GNN spatiotemporal recursive prediction window.
                    </p>
                    <select
                      value={config.forecastHorizon}
                      onChange={(e) =>
                        updateConfig('forecastHorizon', e.target.value)
                      }
                      className="w-full bg-surface-container text-on-surface font-body-md text-body-md px-space-sm py-space-xs rounded focus:outline-none cursor-pointer mt-space-xs"
                    >
                      <option>T+15m to T+60m (LSTM-GNN Realtime)</option>
                      <option>T+30m to T+120m (Extended Highway Model)</option>
                      <option>T+05m (Ultra-fast Micro-Flow Dispatch)</option>
                    </select>
                  </div>

                  {/* Control 5: Green Wave Auto-Preemption */}
                  <div className="flex items-center justify-between p-space-sm rounded-lg bg-surface-container-low/60">
                    <div className="flex flex-col pr-space-sm">
                      <span className="font-title-sm text-title-sm text-on-surface">
                        Auto-Preempt Green Corridor
                      </span>
                      <span className="font-body-sm text-body-sm text-on-surface-variant">
                        Authorize automatic SCATS signal preemption for verified 108 ALS units.
                      </span>
                    </div>
                    <label className="relative inline-flex items-center cursor-pointer shrink-0">
                      <input
                        type="checkbox"
                        checked={config.autoPreemptGreen}
                        onChange={(e) =>
                          updateConfig('autoPreemptGreen', e.target.checked)
                        }
                        className="sr-only peer"
                      />
                      <div className="w-11 h-6 bg-surface-container-highest rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-on-surface after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary" />
                    </label>
                  </div>
                </>
              )}
            </div>
          )}

          {/* Column 2: 108/112 CAD & Emergency Gateway Interoperability */}
          {showCadColumn && (
            <div
              className={`${
                activeTab === 'ai' ? 'lg:col-span-4' : 'lg:col-span-12'
              } flex flex-col gap-space-md p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-sm`}
            >
              <div className="flex items-center justify-between pb-space-xs">
                <div className="flex items-center gap-space-xs">
                  <ShieldAlert className="w-5 h-5 p-0.5 rounded bg-secondary-container/20 text-secondary-fixed" />
                  <span className="font-headline-md text-headline-md text-on-surface">
                    CAD Gateway Interlink
                  </span>
                </div>
                <span className="px-space-xs py-0.5 rounded bg-secondary/10 text-secondary font-telemetry-sm text-telemetry-sm">
                  SYNC ACTIVE
                </span>
              </div>

              {/* Gateway Environment Mode */}
              <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                <span className="font-title-sm text-title-sm text-on-surface">
                  Integration Environment Mode
                </span>
                <div className="grid grid-cols-2 gap-space-xs mt-space-xs">
                  <label
                    className={`flex items-center gap-space-xs p-space-xs rounded cursor-pointer ${
                      config.gatewayMode === 'sandbox'
                        ? 'bg-primary-container/20 text-primary font-semibold'
                        : 'bg-surface-container text-on-surface-variant'
                    }`}
                  >
                    <input
                      type="radio"
                      name="gateway_mode"
                      checked={config.gatewayMode === 'sandbox'}
                      onChange={() => updateConfig('gatewayMode', 'sandbox')}
                      className="accent-primary"
                    />
                    <span className="font-title-sm text-title-sm">Simulated Sandbox</span>
                  </label>
                  <label
                    className={`flex items-center gap-space-xs p-space-xs rounded cursor-pointer ${
                      config.gatewayMode === 'production'
                        ? 'bg-primary-container/20 text-primary font-semibold'
                        : 'bg-surface-container text-on-surface-variant'
                    }`}
                  >
                    <input
                      type="radio"
                      name="gateway_mode"
                      checked={config.gatewayMode === 'production'}
                      onChange={() => updateConfig('gatewayMode', 'production')}
                      className="accent-primary"
                    />
                    <span className="font-title-sm text-title-sm">Production Gov CAD</span>
                  </label>
                </div>
              </div>

                            {/* API keys / env integration status (honest, from src/config.js) */}
              <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                <span className="font-title-sm text-title-sm text-on-surface">
                  API Keys &amp; Integrations (env)
                </span>
                {integrationStatus.map((item) => (
                  <div key={item.name} className="flex items-center justify-between gap-space-xs">
                    <span className="font-body-sm text-body-sm text-on-surface-variant">{item.name}</span>
                    <span className={`font-telemetry-sm text-telemetry-sm ${item.configured ? 'text-secondary' : 'text-on-surface-variant'}`}>
                      {item.configured ? 'Configured' : 'Not configured'} — {item.detail}
                    </span>
                  </div>
                ))}
                <span className="font-body-sm text-body-sm text-on-surface-variant">
                  Keys go in .env / Vercel Environment Variables only — never in chat or git. See frontend/.env.example.
                </span>
              </div>

{/* CAD Webhook Endpoint & Ping Check */}
              <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                <div className="flex items-center justify-between">
                  <label
                    className="font-title-sm text-title-sm text-on-surface"
                    htmlFor="cad-endpoint-input"
                  >
                    CAD Webhook Dispatch Endpoint
                  </label>
                  <span className="font-telemetry-sm text-telemetry-sm text-secondary flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-secondary" /> 200 OK • 14ms
                  </span>
                </div>
                <div className="flex items-center gap-space-xs mt-space-xs">
                  <input
                    id="cad-endpoint-input"
                    type="text"
                    readOnly
                    value={config.cadEndpoint}
                    className="w-full px-space-sm py-space-xs rounded bg-surface-container text-primary font-telemetry-sm text-telemetry-sm focus:outline-none truncate"
                  />
                  <button
                    type="button"
                    onClick={handlePing}
                    className="shrink-0 px-space-sm py-space-xs rounded bg-surface-container-high hover:bg-surface-bright text-on-surface font-title-sm text-title-sm cursor-pointer"
                  >
                    {pingState === 'pinging' ? '...' : pingState === 'ok' ? '14ms' : 'Ping'}
                  </button>
                </div>
              </div>

              {/* Automated Trigger Matrix */}
              <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                <span className="font-title-sm text-title-sm text-on-surface">
                  Automated Incident Escalation Matrix
                </span>
                <div className="flex flex-col gap-space-xs mt-space-xs font-body-sm text-body-sm text-on-surface">
                  <label className="flex items-start gap-space-xs cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.autoAlert108}
                      onChange={(e) => updateConfig('autoAlert108', e.target.checked)}
                      className="mt-1 accent-primary rounded"
                    />
                    <span>
                      Auto-alert 108 Emergency Ambulance on P1 Critical (Impact &gt; 35g)
                    </span>
                  </label>
                  <label className="flex items-start gap-space-xs cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.autoNotifyPcr}
                      onChange={(e) => updateConfig('autoNotifyPcr', e.target.checked)}
                      className="mt-1 accent-primary rounded"
                    />
                    <span>
                      Auto-notify nearest PCR Highway Patrol Van (within 3.0 km radius)
                    </span>
                  </label>
                  <label className="flex items-start gap-space-xs cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.transmitVmsDetour}
                      onChange={(e) =>
                        updateConfig('transmitVmsDetour', e.target.checked)
                      }
                      className="mt-1 accent-primary rounded"
                    />
                    <span>
                      Transmit automated VMS detour warnings to upstream highway matrix
                    </span>
                  </label>
                </div>
              </div>

              {/* Target SLA Threshold */}
              <div className="flex flex-col gap-space-xs p-space-sm rounded-lg bg-surface-container-low/60">
                <div className="flex items-center justify-between">
                  <label
                    className="font-title-sm text-title-sm text-on-surface"
                    htmlFor="input-sla"
                  >
                    Golden Hour Response Target SLA
                  </label>
                  <span className="font-telemetry-md text-telemetry-md text-tertiary font-bold">
                    {Number(config.goldenHourSla).toFixed(1)} min
                  </span>
                </div>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  Triggers Tier-1 dispatch supervisor alarm if verified ambulance arrival ETA exceeds 3.5 minutes.
                </p>
                <div className="flex items-center gap-space-sm mt-space-xs">
                  <input
                    id="input-sla"
                    type="number"
                    step="0.5"
                    min="1"
                    max="15"
                    value={config.goldenHourSla}
                    onChange={(e) =>
                      updateConfig('goldenHourSla', Number(e.target.value) || 4.0)
                    }
                    className="w-24 px-space-sm py-space-xs rounded bg-surface-container text-on-surface font-telemetry-md text-telemetry-md focus:outline-none"
                  />
                  <span className="font-body-sm text-body-sm text-on-surface-variant">
                    Minutes from incident flag to on-scene
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Column 3: Operator Access Control & Active Personnel */}
          {showRbacColumn && (
            <div
              className={`${
                activeTab === 'ai' ? 'lg:col-span-4' : 'lg:col-span-12'
              } flex flex-col gap-space-md p-space-md rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-sm`}
            >
              <div className="flex items-center justify-between pb-space-xs">
                <div className="flex items-center gap-space-xs">
                  <UserCheck className="w-5 h-5 p-0.5 rounded bg-surface-tint/10 text-primary" />
                  <span className="font-headline-md text-headline-md text-on-surface">
                    Role-Based Access Control
                  </span>
                </div>
                <span className="px-space-xs py-0.5 rounded bg-surface-container-high text-on-surface-variant font-telemetry-sm text-telemetry-sm">
                  {operators.length} ACTIVE
                </span>
              </div>

              <div className="flex flex-col gap-space-xs overflow-y-auto max-h-[380px] pr-1">
                {operators.map((op) => {
                  const statusClass =
                    op.tone === 'secondary'
                      ? 'bg-secondary/10 text-secondary'
                      : op.tone === 'tertiary'
                      ? 'bg-surface-container-high text-tertiary'
                      : 'bg-surface-container-high text-on-surface-variant';
                  return (
                    <div
                      key={`${op.name}-${op.role}`}
                      className="p-space-sm rounded-lg bg-surface-container-low/60 flex items-center justify-between"
                    >
                      <div className="flex items-center gap-space-sm">
                        <div
                          className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-body-sm ${op.avatarBg}`}
                        >
                          {op.initials}
                        </div>
                        <div className="flex flex-col">
                          <span className="font-title-sm text-title-sm text-on-surface">
                            {op.name}{' '}
                            {op.isSelf && (
                              <span className="text-secondary font-telemetry-sm text-telemetry-sm">
                                (You)
                              </span>
                            )}
                          </span>
                          <span className="font-body-sm text-body-sm text-on-surface-variant">
                            {op.role}
                          </span>
                        </div>
                      </div>
                      <span
                        className={`px-space-xs py-0.5 rounded font-telemetry-sm text-telemetry-sm ${statusClass}`}
                      >
                        {op.status}
                      </span>
                    </div>
                  );
                })}
              </div>

              {showInviteForm && (
                <form
                  onSubmit={handleInviteOperator}
                  className="p-space-sm rounded-lg bg-surface-container-low flex flex-col gap-space-xs"
                >
                  <input
                    type="text"
                    placeholder="Operator name (e.g. S. Patnaik)"
                    value={inviteName}
                    onChange={(e) => setInviteName(e.target.value)}
                    className="px-space-sm py-space-xs rounded bg-surface-container text-on-surface font-body-sm text-body-sm focus:outline-none"
                  />
                  <div className="flex items-center gap-space-xs">
                    <select
                      value={inviteRole}
                      onChange={(e) => setInviteRole(e.target.value)}
                      className="flex-1 px-space-sm py-space-xs rounded bg-surface-container text-on-surface font-body-sm text-body-sm focus:outline-none"
                    >
                      <option>Traffic Systems Eng • Level 2</option>
                      <option>108 CAD Dispatcher • Level 2</option>
                      <option>Audit Observer • Level 1</option>
                    </select>
                    <button
                      type="submit"
                      className="px-space-sm py-space-xs rounded bg-primary text-on-primary font-title-sm text-body-sm cursor-pointer"
                    >
                      Add
                    </button>
                  </div>
                </form>
              )}

              <div className="flex items-center gap-space-xs pt-space-xs">
                <button
                  type="button"
                  onClick={() => setShowInviteForm((prev) => !prev)}
                  className="flex-1 py-space-xs px-space-sm rounded-lg bg-surface-container-high hover:bg-surface-bright text-on-surface font-title-sm text-title-sm flex items-center justify-center gap-space-xs transition-colors cursor-pointer"
                >
                  <UserPlus className="w-4 h-4" />
                  <span>Invite Personnel</span>
                </button>
                <button
                  type="button"
                  onClick={() => showToast('Odisha State PKI RBAC keys verified (TLS 1.3)')}
                  className="py-space-xs px-space-sm rounded-lg bg-surface-container-high hover:bg-surface-bright text-primary font-title-sm text-title-sm flex items-center justify-center gap-space-xs transition-colors cursor-pointer"
                >
                  <KeyRound className="w-4 h-4" />
                  <span>RBAC Keys</span>
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Cryptographic System Audit & Tamper-Proof Event Log */}
      {showAuditSection && (
        <div className="mt-space-lg rounded-xl bg-surface-container/70 backdrop-blur-xl shadow-sm p-space-md flex flex-col gap-space-md">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-space-xs">
            <div className="flex items-center gap-space-xs">
              <ReceiptText className="w-5 h-5 p-0.5 rounded bg-primary/10 text-primary" />
              <span className="font-headline-md text-headline-md text-on-surface">
                Cryptographic Audit &amp; Ledger Logs
              </span>
            </div>
            <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <span>
                Odisha State PKI Cert:{' '}
                <span className="text-secondary font-mono">0x7F9A...B302</span>
              </span>
              <span className="text-outline-variant">•</span>
              <span className="text-secondary flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-secondary" /> IMMUTABLE
              </span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left font-body-sm text-body-sm">
              <thead>
                <tr className="text-on-surface-variant font-telemetry-sm text-telemetry-sm uppercase border-b border-surface-container-highest/40">
                  <th className="py-space-xs pr-space-md font-medium">Timestamp (IST)</th>
                  <th className="py-space-xs pr-space-md font-medium">
                    Administrative Event / Action Executed
                  </th>
                  <th className="py-space-xs pr-space-md font-medium">Authorized Identity</th>
                  <th className="py-space-xs pr-space-md font-medium font-mono">
                    SHA-256 Hash Digest
                  </th>
                  <th className="py-space-xs text-right font-medium">Ledger State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-container-highest/20 font-telemetry-sm text-telemetry-sm">
                {auditLogs.map((log) => {
                  const idColor =
                    log.identityTone === 'secondary'
                      ? 'text-secondary font-medium'
                      : log.identityTone === 'primary'
                      ? 'text-primary'
                      : 'text-on-surface-variant';
                  const stateBadge =
                    log.stateTone === 'secondary'
                      ? 'bg-secondary/10 text-secondary'
                      : 'bg-primary/10 text-primary';
                  return (
                    <tr
                      key={log.id}
                      className="hover:bg-surface-container-high/40 transition-colors"
                    >
                      <td className="py-space-sm pr-space-md text-on-surface whitespace-nowrap">
                        {log.timestamp}
                      </td>
                      <td className="py-space-sm pr-space-md text-on-surface font-body-sm text-body-sm">
                        {log.event}
                      </td>
                      <td
                        className={`py-space-sm pr-space-md font-body-sm text-body-sm ${idColor}`}
                      >
                        {log.identity}
                      </td>
                      <td className="py-space-sm pr-space-md font-mono text-on-surface-variant">
                        {log.hash}
                      </td>
                      <td className="py-space-sm text-right whitespace-nowrap">
                        <span className={`px-space-xs py-0.5 rounded ${stateBadge}`}>
                          {log.state}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Hackathon Demonstration Disclaimer Banner */}
      <div className="mt-space-lg p-space-md rounded-xl bg-surface-container-low/90 backdrop-blur-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-space-sm shadow-sm">
        <div className="flex items-center gap-space-sm">
          <Info className="w-5 h-5 text-primary shrink-0" />
          <div className="flex flex-col">
            <span className="font-title-sm text-title-sm text-on-surface font-semibold">
              DEMO SIMULATION ACTIVE • Smart Odisha Hackathon
            </span>
            <span className="font-body-sm text-body-sm text-on-surface-variant">
              System administration parameters, simulated RTSP edge thresholds, and CAD integration endpoints are running in sandbox emulation. Live real-world government API dispatch requires authorized NIC/C-DAC PKI credential clearance.
            </span>
          </div>
        </div>
        <span className="shrink-0 px-space-sm py-1 rounded bg-primary-container text-on-primary-container font-telemetry-sm text-telemetry-sm font-bold uppercase tracking-wider">
          SANDBOX READY
        </span>
      </div>
    </div>
  );
}
