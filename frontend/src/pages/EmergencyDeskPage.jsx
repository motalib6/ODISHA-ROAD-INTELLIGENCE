import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Ambulance,
  Check,
  CheckCircle2,
  ChevronRight,
  Download,
  Flag,
  Info,
  LocateFixed,
  Radio,
  RefreshCw,
  Send,
  ShieldAlert,
  Truck,
  XCircle,
} from 'lucide-react';
import {
  INITIAL_EMERGENCY_INCIDENTS,
  INITIAL_WORKFLOW_LOG,
} from '../data/mockAdminData';

const formatIstTime = () =>
  new Date().toLocaleTimeString('en-GB', { hour12: false });

export default function EmergencyDeskPage() {
  const [incidents, setIncidents] = useState(INITIAL_EMERGENCY_INCIDENTS);
  const [selectedId, setSelectedId] = useState(INITIAL_EMERGENCY_INCIDENTS[0].id);
  const [filterTab, setFilterTab] = useState('all');
  const [workflowLog, setWorkflowLog] = useState(INITIAL_WORKFLOW_LOG);
  const [toastMessage, setToastMessage] = useState(null);
  const [mapHighlighted, setMapHighlighted] = useState(false);

  const pushToast = (msg) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage((prev) => (prev === msg ? null : prev));
    }, 3000);
  };

  const prependLog = (title, meta, tone = 'primary') => {
    setWorkflowLog((prev) => [
      {
        id: `log-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        title,
        meta: `${formatIstTime()} IST • ${meta}`,
        tone,
      },
      ...prev,
    ]);
  };

  const selectedIncident = useMemo(
    () => incidents.find((inc) => inc.id === selectedId) || incidents[0] || null,
    [incidents, selectedId]
  );

  const counts = useMemo(() => {
    const pending = incidents.filter((i) => i.status === 'pending').length;
    const verified = incidents.filter((i) => i.status === 'verified').length;
    const critical = incidents.filter((i) => i.severity === 'critical').length;
    const moderate = incidents.filter((i) => i.severity === 'moderate').length;
    const activeUnits = incidents.reduce(
      (acc, i) =>
        acc + i.units.filter((u) => u.status === 'En Route' || u.status === 'On-Site').length,
      0
    );
    const greenWaves = incidents.filter((i) => i.greenWaveActive).length;
    const preemptedSignals = incidents.reduce(
      (acc, i) => acc + (i.greenWaveActive ? i.preemptedSignals || 6 : 0),
      0
    );
    return {
      all: incidents.length,
      pending,
      verified,
      critical,
      moderate,
      activeUnits,
      greenWaves,
      preemptedSignals,
    };
  }, [incidents]);

  const filteredIncidents = useMemo(() => {
    if (filterTab === 'all') return incidents;
    return incidents.filter((i) => i.status === filterTab);
  }, [incidents, filterTab]);

  const handleSimulateHandoff = () => {
    if (!selectedIncident) return;
    setIncidents((prev) =>
      prev.map((inc) =>
        inc.id === selectedIncident.id
          ? {
              ...inc,
              cadTransmitted: true,
              timeline: inc.timeline.map((step, idx) =>
                idx === 2 && step.state === 'pending'
                  ? { ...step, state: 'done', time: `${formatIstTime()} IST` }
                  : step
              ),
            }
          : inc
      )
    );
    prependLog(
      `Simulated 108/112 CAD Re-Sync Sent (${selectedIncident.shortId})`,
      'Sandbox',
      'secondary'
    );
    pushToast(`108/112 CAD payload synced for ${selectedIncident.id} (Simulated)`);
  };

  const handleExportCadLog = () => {
    const payload = {
      exportedAt: new Date().toISOString(),
      mode: 'SIMULATED_SANDBOX',
      activeIncidents: incidents.map((i) => ({
        id: i.id,
        location: i.location,
        status: i.status,
        priority: i.priority,
        greenWaveActive: i.greenWaveActive,
        cadTransmitted: i.cadTransmitted,
      })),
      workflowLog,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `odisha-cad-log-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    prependLog('CAD Dispatch Log Exported (JSON)', 'Operator Rajesh S.', 'primary');
    pushToast('Exported CAD dispatch log (JSON)');
  };

  const handleVerifyAndEscalate = () => {
    if (!selectedIncident) return;
    const now = `${formatIstTime()} IST`;
    setIncidents((prev) =>
      prev.map((inc) => {
        if (inc.id !== selectedIncident.id) return inc;
        return {
          ...inc,
          status: 'verified',
          badgeLabel: inc.severity === 'critical' ? 'High Severity' : 'Verified',
          statusSummary: 'Verified • CAD Packaged',
          cadTransmitted: true,
          units: inc.units.map((u) =>
            u.status === 'Standby'
              ? { ...u, status: 'En Route', eta: 'ETA 3 min', detail: 'Dispatched via CAD' }
              : u
          ),
          timeline: inc.timeline.map((step, idx) => {
            if (idx <= 2) return { ...step, state: 'done', time: step.time === 'Pending' || step.time === 'Awaiting' ? now : step.time };
            if (idx === 3) return { ...step, state: 'active', time: now };
            return step;
          }),
        };
      })
    );
    prependLog(
      `Operator Rajesh S. Verified & Escalated ${selectedIncident.shortId}`,
      selectedIncident.priority,
      'secondary'
    );
    pushToast(`${selectedIncident.id} verified and escalated to 108/112 CAD`);
  };

  const handleMarkResponseUpdated = () => {
    if (!selectedIncident) return;
    const now = `${formatIstTime()} IST`;
    setIncidents((prev) =>
      prev.map((inc) => {
        if (inc.id !== selectedIncident.id) return inc;
        const activeIdx = inc.timeline.findIndex((s) => s.state === 'active');
        const nextTimeline = inc.timeline.map((step, idx) => {
          if (activeIdx === -1) return step;
          if (idx === activeIdx) return { ...step, state: 'done', time: now };
          if (idx === activeIdx + 1) return { ...step, state: 'active', time: now };
          return step;
        });
        const allDone = activeIdx === inc.timeline.length - 1;
        return {
          ...inc,
          badgeLabel: allDone ? 'Resolved' : 'En Route',
          timeline: nextTimeline,
        };
      })
    );
    prependLog(
      `Response Milestone Updated (${selectedIncident.shortId})`,
      'CAD Telemetry',
      'primary'
    );
    pushToast(`Updated response timeline for ${selectedIncident.id}`);
  };

  const handleToggleGreenWave = () => {
    if (!selectedIncident) return;
    const nextState = !selectedIncident.greenWaveActive;
    setIncidents((prev) =>
      prev.map((inc) =>
        inc.id === selectedIncident.id
          ? {
              ...inc,
              greenWaveActive: nextState,
              preemptedSignals: nextState ? 6 : 0,
            }
          : inc
      )
    );
    prependLog(
      nextState
        ? `Green-Wave Preemption Activated (${selectedIncident.shortId})`
        : `Green-Wave Preemption Released (${selectedIncident.shortId})`,
      nextState ? '6 Signals' : 'Normal Cycle',
      nextState ? 'secondary' : 'primary'
    );
    pushToast(
      nextState
        ? `Green-Wave corridor activated (6 signals preempted)`
        : `Green-Wave corridor released back to adaptive cycle`
    );
  };

  const handleCycleUnitStatus = (unitId) => {
    if (!selectedIncident) return;
    const order = ['Standby', 'En Route', 'On-Site'];
    let newStatusLabel = '';
    setIncidents((prev) =>
      prev.map((inc) => {
        if (inc.id !== selectedIncident.id) return inc;
        return {
          ...inc,
          units: inc.units.map((u) => {
            if (u.id !== unitId) return u;
            const nextIdx = (order.indexOf(u.status) + 1) % order.length;
            const nextStatus = order[nextIdx];
            newStatusLabel = nextStatus;
            return {
              ...u,
              status: nextStatus,
              eta:
                nextStatus === 'On-Site'
                  ? 'On-Site'
                  : nextStatus === 'En Route'
                  ? 'ETA 3 min'
                  : 'Standby',
            };
          }),
        };
      })
    );
    if (newStatusLabel) {
      prependLog(
        `Unit ${unitId} Status → ${newStatusLabel} (${selectedIncident.shortId})`,
        '108/112 CAD',
        'primary'
      );
    }
  };

  const handleViewLocation = () => {
    if (!selectedIncident) return;
    setMapHighlighted(true);
    setTimeout(() => setMapHighlighted(false), 1800);
    pushToast(`Focused GIS Map on ${selectedIncident.location} (${selectedIncident.cameraId})`);
  };

  const handleRejectAlert = () => {
    if (!selectedIncident) return;
    const rejectedId = selectedIncident.id;
    const remaining = incidents.filter((i) => i.id !== rejectedId);
    setIncidents(remaining);
    if (remaining.length > 0) {
      setSelectedId(remaining[0].id);
    }
    prependLog(`Alert Rejected as False Positive (${rejectedId})`, 'Operator Rajesh S.', 'error');
    pushToast(`Alert ${rejectedId} dismissed from active queue`);
  };

  return (
    <div className="flex flex-col w-full gap-space-lg pb-space-xl">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-space-sm px-space-md py-space-sm rounded-xl bg-surface-container-high/95 backdrop-blur-xl border border-primary/30 text-on-surface shadow-xl">
          <CheckCircle2 className="w-4 h-4 text-secondary shrink-0" />
          <span className="font-body-sm text-body-sm">{toastMessage}</span>
        </div>
      )}

      {/* Top Header & Action Bar */}
      <section className="flex flex-col gap-space-md pt-space-md">
        <div className="flex flex-col xl:flex-row xl:items-end justify-between gap-space-md">
          <div className="flex flex-col gap-space-xs">
            <div className="flex items-center gap-space-sm flex-wrap">
              <span className="px-space-sm py-space-xs rounded-full bg-error-container/80 text-on-error-container font-badge-label text-badge-label uppercase tracking-wider flex items-center gap-space-xs">
                <span className="h-1.5 w-1.5 rounded-full bg-error animate-ping" />
                CAD Operations Desk
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                NODE: BBSR-CMD-07 • SLA TARGET &lt; 4.0 MIN
              </span>
            </div>
            <h1 className="font-headline-xl text-headline-xl text-on-surface tracking-tight">
              Emergency Response Desk &amp; 108/112 CAD Coordination
            </h1>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl">
              Real-time incident escalation, ambulance &amp; PCR dispatch orchestration, and emergency green-wave tracking across Bhubaneswar.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-space-sm shrink-0">
            <button
              type="button"
              onClick={handleSimulateHandoff}
              className="flex items-center gap-space-sm px-space-md py-space-sm rounded-lg bg-primary-container text-on-primary-container font-title-sm text-title-sm shadow-lg shadow-primary/20 hover:bg-primary transition-all cursor-pointer"
            >
              <Send className="w-4 h-4" />
              <span>Simulate 108/112 Hand-off</span>
            </button>
            <button
              type="button"
              onClick={handleExportCadLog}
              className="flex items-center gap-space-sm px-space-md py-space-sm rounded-lg bg-surface-container-high/80 backdrop-blur-md text-on-surface font-title-sm text-title-sm hover:bg-surface-bright transition-all cursor-pointer"
            >
              <Download className="w-4 h-4 text-primary" />
              <span>Export CAD Log</span>
            </button>
          </div>
        </div>

        {/* Prominent DEMO NOTICE Banner */}
        <div className="flex items-center justify-between gap-space-md px-space-md py-space-sm rounded-xl bg-tertiary-container/15 backdrop-blur-md shadow-sm">
          <div className="flex items-center gap-space-sm">
            <Info className="w-5 h-5 text-tertiary shrink-0" />
            <p className="font-body-sm text-body-sm text-tertiary-fixed">
              <span className="font-badge-label text-badge-label uppercase tracking-wider text-tertiary mr-space-xs">
                DEMO SIMULATION ACTIVE:
              </span>
              Simulated 108/112 CAD hand-off and emergency coordination workflow. Does not represent live government dispatch integration.
            </p>
          </div>
          <span className="hidden md:inline-flex font-telemetry-sm text-telemetry-sm text-tertiary shrink-0">
            SANDBOX MODE v4.2
          </span>
        </div>
      </section>

      {/* Top KPI Strip (4 Glass Cards) */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-gutter-desktop">
        {/* KPI 1 */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/75 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between gap-space-sm">
          <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-error/10 blur-2xl pointer-events-none" />
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
              Pending Accident Alerts
            </span>
            <span className="px-space-sm py-space-xs rounded-full bg-error-container text-on-error-container font-badge-label text-badge-label uppercase">
              Urgent
            </span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="font-telemetry-lg text-telemetry-lg text-error">{counts.pending}</span>
            <svg className="w-16 h-6 text-error" fill="none" viewBox="0 0 64 24">
              <path
                d="M2 20L14 16L24 18L36 8L48 12L62 4"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
              />
            </svg>
          </div>
          <span className="font-body-sm text-body-sm text-on-surface-variant">
            Awaiting Operator Verification
          </span>
        </div>

        {/* KPI 2 */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/75 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between gap-space-sm">
          <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-tertiary/10 blur-2xl pointer-events-none" />
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
              Verified Active Incidents
            </span>
            <AlertTriangle className="w-5 h-5 text-tertiary" />
          </div>
          <div className="flex items-baseline justify-between">
            <span className="font-telemetry-lg text-telemetry-lg text-on-surface">
              {counts.verified}
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-tertiary">
              {counts.critical} Critical • {counts.moderate} Mod
            </span>
          </div>
          <span className="font-body-sm text-body-sm text-on-surface-variant">
            {counts.critical} Critical, {counts.moderate} Moderate
          </span>
        </div>

        {/* KPI 3 */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/75 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between gap-space-sm">
          <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-primary/10 blur-2xl pointer-events-none" />
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
              108 / 112 Units Dispatched
            </span>
            <Truck className="w-5 h-5 text-primary" />
          </div>
          <div className="flex items-baseline justify-between">
            <span className="font-telemetry-lg text-telemetry-lg text-primary">
              {counts.activeUnits} Active
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">SLA: 3.4m</span>
          </div>
          <span className="font-body-sm text-body-sm text-on-surface-variant">
            Avg Dispatch SLA: 3.4 min
          </span>
        </div>

        {/* KPI 4 */}
        <div className="relative overflow-hidden rounded-xl bg-surface-container/75 backdrop-blur-xl p-space-md shadow-md flex flex-col justify-between gap-space-sm">
          <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-secondary/10 blur-2xl pointer-events-none" />
          <div className="flex items-center justify-between">
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
              Green-Wave Corridors
            </span>
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-secondary" />
            </span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="font-telemetry-lg text-telemetry-lg text-secondary">
              {counts.greenWaves} Active
            </span>
            <span className="font-telemetry-sm text-telemetry-sm text-secondary">
              {counts.preemptedSignals} Signals
            </span>
          </div>
          <span className="font-body-sm text-body-sm text-on-surface-variant">
            {counts.greenWaves > 0
              ? `Unit #14 • ${counts.preemptedSignals} Signals Preempted`
              : 'No active signal preemption'}
          </span>
        </div>
      </section>

      {/* Main 3-Column Asymmetric Control-Room Layout */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-desktop items-start">
        {/* Left Column: Incident Queue & Triage List (3 cols) */}
        <div className="lg:col-span-3 flex flex-col gap-space-md bg-surface-container-low/80 backdrop-blur-xl rounded-xl p-space-md shadow-lg">
          <div className="flex items-center justify-between">
            <h2 className="font-headline-md text-headline-md text-on-surface">Incident Queue</h2>
            <span className="font-telemetry-sm text-telemetry-sm text-primary">LIVE STREAM</span>
          </div>

          {/* Filter Tabs */}
          <div className="grid grid-cols-3 gap-space-xs p-space-xs rounded-lg bg-surface-container-lowest/80 min-w-0 [&>*]:min-w-0 [&>*]:break-words">
            {[
              { key: 'all', label: `All (${counts.all})` },
              { key: 'pending', label: `Pending (${counts.pending})` },
              { key: 'verified', label: `Verified (${counts.verified})` },
            ].map((tab) => {
              const active = filterTab === tab.key;
              return (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setFilterTab(tab.key)}
                  className={`py-space-xs px-space-xs rounded-md font-badge-label text-badge-label uppercase transition-all cursor-pointer ${
                    active
                      ? 'bg-primary-container text-on-primary-container'
                      : 'text-on-surface-variant hover:text-on-surface'
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          {/* Incident Cards List */}
          <div className="flex flex-col gap-space-sm">
            {filteredIncidents.length === 0 ? (
              <div className="p-space-md rounded-xl bg-surface-container/60 text-center font-body-sm text-body-sm text-on-surface-variant">
                No incidents in this filter queue.
              </div>
            ) : (
              filteredIncidents.map((inc) => {
                const isSelected = selectedIncident?.id === inc.id;
                const badgeClass =
                  inc.severity === 'critical'
                    ? 'bg-error-container text-on-error-container'
                    : inc.status === 'pending'
                    ? 'bg-tertiary-container/25 text-tertiary'
                    : inc.badgeLabel === 'En Route'
                    ? 'bg-secondary-container/25 text-secondary'
                    : 'bg-surface-container-highest text-on-surface';

                return (
                  <div
                    key={inc.id}
                    role="button"
                    tabIndex={0}
                    onClick={() => setSelectedId(inc.id)}
                    onKeyDown={(e) => e.key === 'Enter' && setSelectedId(inc.id)}
                    className={`cursor-pointer rounded-xl p-space-md flex flex-col gap-space-xs transition-all ${
                      isSelected
                        ? 'bg-surface-container-high shadow-[0_0_24px_rgba(239,68,68,0.22)] ring-1 ring-primary/40'
                        : 'bg-surface-container/70 hover:bg-surface-container-high/70'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-space-xs">
                      <span
                        className={`font-telemetry-sm text-telemetry-sm font-bold ${
                          isSelected ? 'text-primary' : 'text-on-surface-variant'
                        }`}
                      >
                        {inc.id}
                      </span>
                      <span
                        className={`px-space-sm py-space-xs rounded-full font-badge-label text-badge-label uppercase ${badgeClass}`}
                      >
                        {inc.badgeLabel}
                      </span>
                    </div>
                    <h3 className="font-title-sm text-title-sm text-on-surface">{inc.location}</h3>
                    <div className="flex items-center gap-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      <span>{inc.cameraId}</span>
                      <span>•</span>
                      <span>{inc.timestamp}</span>
                    </div>
                    <p className="font-body-sm text-body-sm text-on-surface-variant">{inc.type}</p>
                    <div className="flex items-center justify-between pt-space-xs">
                      <span
                        className={`font-telemetry-sm text-telemetry-sm flex items-center gap-space-xs ${
                          inc.status === 'pending'
                            ? 'text-tertiary'
                            : inc.badgeLabel === 'En Route'
                            ? 'text-primary'
                            : 'text-secondary'
                        }`}
                      >
                        {inc.status === 'verified' && (
                          <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
                        )}
                        {inc.statusSummary}
                      </span>
                      {isSelected && <ChevronRight className="w-4 h-4 text-primary" />}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Center Column: Incident Detail, Map & Visual Response Timeline (6 cols) */}
        {selectedIncident ? (
          <div className="lg:col-span-6 flex flex-col gap-space-md">
            {/* Visual Response Status Timeline (5-step horizontal stepper) */}
            <div className="rounded-xl bg-surface-container/80 backdrop-blur-xl p-space-md shadow-lg flex flex-col gap-space-md">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-space-sm">
                  <span className="font-telemetry-sm text-telemetry-sm text-primary uppercase">
                    Active Incident
                  </span>
                  <span className="font-headline-md text-headline-md text-on-surface">
                    {selectedIncident.id}
                  </span>
                </div>
                <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                  ELAPSED: {selectedIncident.elapsed}
                </span>
              </div>

              <div className="grid grid-cols-5 gap-space-xs relative">
                {selectedIncident.timeline.map((step) => {
                  const isDone = step.state === 'done';
                  const isActive = step.state === 'active';
                  return (
                    <div
                      key={step.label}
                      className={`flex flex-col items-center text-center gap-space-xs ${
                        step.state === 'pending' ? 'opacity-50' : ''
                      }`}
                    >
                      {isDone ? (
                        <div className="h-8 w-8 rounded-full bg-secondary text-on-secondary flex items-center justify-center shadow-md">
                          <Check className="w-4 h-4" />
                        </div>
                      ) : isActive ? (
                        <div className="relative h-8 w-8 rounded-full bg-primary-container text-on-primary-container flex items-center justify-center shadow-lg shadow-primary/30">
                          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-50" />
                          <Ambulance className="w-4 h-4 relative" />
                        </div>
                      ) : (
                        <div className="h-8 w-8 rounded-full bg-surface-container-highest text-on-surface-variant flex items-center justify-center">
                          <Flag className="w-4 h-4" />
                        </div>
                      )}
                      <span
                        className={`font-badge-label text-badge-label ${
                          isActive
                            ? 'text-primary'
                            : isDone
                            ? 'text-on-surface'
                            : 'text-on-surface-variant'
                        }`}
                      >
                        {step.label}
                      </span>
                      <span
                        className={`font-telemetry-sm text-telemetry-sm ${
                          isActive
                            ? 'text-primary'
                            : isDone
                            ? 'text-secondary'
                            : 'text-on-surface-variant'
                        }`}
                      >
                        {step.time}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Incident Location Map & Evidence Split */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-space-md">
              {/* Interactive Bhubaneswar GIS Mini-Map (7 cols) */}
              <div
                className={`md:col-span-7 relative rounded-xl overflow-hidden bg-surface-container-lowest shadow-lg min-h-[280px] transition-all ${
                  mapHighlighted ? 'ring-2 ring-primary shadow-primary/30' : ''
                }`}
              >
                <div
                  className="w-full h-full min-h-[280px] bg-cover bg-center"
                  style={{ backgroundImage: `url('${selectedIncident.mapImage}')` }}
                />
                <div className="absolute inset-0 bg-gradient-to-t from-surface-container-lowest/90 via-surface-container-lowest/20 to-transparent pointer-events-none" />

                {/* Top Map HUD */}
                <div className="absolute top-space-sm left-space-sm right-space-sm flex items-center justify-between gap-space-xs">
                  <span className="px-space-sm py-space-xs rounded-lg bg-surface-container-lowest/85 backdrop-blur-md font-telemetry-sm text-telemetry-sm text-primary">
                    {selectedIncident.corridorTag}
                  </span>
                  <button
                    type="button"
                    onClick={handleToggleGreenWave}
                    className={`px-space-sm py-space-xs rounded-lg font-badge-label text-badge-label uppercase cursor-pointer transition-all ${
                      selectedIncident.greenWaveActive
                        ? 'bg-secondary/90 text-on-secondary'
                        : 'bg-surface-container-high/90 text-on-surface-variant hover:text-on-surface'
                    }`}
                  >
                    {selectedIncident.greenWaveActive ? 'Green-Wave Active' : 'Enable Green-Wave'}
                  </button>
                </div>

                {/* Simulated Vector Route & Pins Overlay */}
                <svg
                  className="absolute inset-0 w-full h-full pointer-events-none"
                  viewBox="0 0 400 280"
                >
                  <path
                    d="M 70 210 Q 150 160 210 135 T 330 70"
                    fill="none"
                    stroke={selectedIncident.greenWaveActive ? '#4fdbc8' : '#4cd7f5'}
                    strokeDasharray="6 4"
                    strokeWidth="3"
                  />
                  <circle cx="210" cy="135" fill="#ffb4ab" r="8" />
                  <circle cx="110" cy="185" fill="#4cd7f5" r="6" />
                  <circle cx="330" cy="70" fill="#4fdbc8" r="7" />
                </svg>

                {/* Bottom Map Legend */}
                <div className="absolute bottom-space-sm left-space-sm right-space-sm p-space-sm rounded-lg bg-surface-container-lowest/85 backdrop-blur-md flex flex-wrap items-center justify-between gap-space-xs">
                  <div className="flex items-center gap-space-xs">
                    <span className="h-2.5 w-2.5 rounded-full bg-error" />
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface">
                      {selectedIncident.shortId}
                    </span>
                  </div>
                  <div className="flex items-center gap-space-xs">
                    <span className="h-2.5 w-2.5 rounded-full bg-primary" />
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface">
                      {selectedIncident.units[0]?.id || 'UNIT'} (2.1 km)
                    </span>
                  </div>
                  <div className="flex items-center gap-space-xs">
                    <span className="h-2.5 w-2.5 rounded-full bg-secondary" />
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface">
                      {selectedIncident.hospital.name.split(' ').slice(0, 2).join(' ')} (
                      {selectedIncident.hospital.distance})
                    </span>
                  </div>
                </div>
              </div>

              {/* Compact Incident Evidence Preview Card (5 cols) */}
              <div className="md:col-span-5 rounded-xl bg-surface-container/80 backdrop-blur-xl p-space-sm shadow-lg flex flex-col justify-between gap-space-sm">
                <div className="flex items-center justify-between px-space-xs">
                  <span className="font-telemetry-sm text-telemetry-sm text-primary">
                    {selectedIncident.cameraId}
                  </span>
                  <span className="px-space-xs py-space-xs rounded bg-error-container text-on-error-container font-badge-label text-badge-label">
                    YOLOv8
                  </span>
                </div>
                <div className="relative rounded-lg overflow-hidden h-40 bg-surface-container-lowest">
                  <img
                    alt={`${selectedIncident.type} at ${selectedIncident.location}`}
                    className="w-full h-full object-cover"
                    src={selectedIncident.snapshotImage}
                  />
                  {/* AI Bounding Box Overlay */}
                  <div className="absolute left-6 top-10 w-28 h-16 bg-error/15 outline outline-2 outline-error rounded-sm">
                    <span className="absolute -top-4 left-0 px-1 bg-error text-on-error font-telemetry-sm text-telemetry-sm">
                      COLLISION {selectedIncident.aiConfidence}%
                    </span>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-space-xs">
                  <div className="p-space-xs rounded-lg bg-surface-container-high/70 flex flex-col">
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      Peak Impact
                    </span>
                    <span className="font-title-sm text-title-sm text-error">
                      {selectedIncident.peakImpact}
                    </span>
                  </div>
                  <div className="p-space-xs rounded-lg bg-surface-container-high/70 flex flex-col">
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      Debris Zone
                    </span>
                    <span className="font-title-sm text-title-sm text-tertiary">
                      {selectedIncident.debrisRadius}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Primary Action Bar */}
            <div className="rounded-xl bg-surface-container/80 backdrop-blur-xl p-space-md shadow-lg flex flex-wrap items-center justify-between gap-space-sm">
              <div className="flex flex-wrap items-center gap-space-sm">
                <button
                  type="button"
                  onClick={handleVerifyAndEscalate}
                  className="px-space-md py-space-sm rounded-lg bg-primary-container text-on-primary-container font-title-sm text-title-sm hover:bg-primary transition-all cursor-pointer flex items-center gap-space-xs"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Verify &amp; Escalate</span>
                </button>
                <button
                  type="button"
                  onClick={handleMarkResponseUpdated}
                  className="px-space-md py-space-sm rounded-lg bg-secondary text-on-secondary font-title-sm text-title-sm hover:bg-secondary-fixed transition-all cursor-pointer flex items-center gap-space-xs"
                >
                  <RefreshCw className="w-4 h-4" />
                  <span>Mark Response Updated</span>
                </button>
                <button
                  type="button"
                  onClick={handleViewLocation}
                  className="px-space-md py-space-sm rounded-lg bg-surface-container-high text-on-surface font-title-sm text-title-sm hover:bg-surface-bright transition-all cursor-pointer flex items-center gap-space-xs"
                >
                  <LocateFixed className="w-4 h-4 text-primary" />
                  <span>View Location</span>
                </button>
              </div>
              <button
                type="button"
                onClick={handleRejectAlert}
                className="px-space-md py-space-sm rounded-lg bg-error-container/40 text-error font-title-sm text-title-sm hover:bg-error-container hover:text-on-error-container transition-all cursor-pointer flex items-center gap-space-xs"
              >
                <XCircle className="w-4 h-4" />
                <span>Reject Alert</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="lg:col-span-6 rounded-xl bg-surface-container/80 p-space-xl text-center text-on-surface-variant">
            All active alerts have been triaged.
          </div>
        )}

        {/* Right Column: 108 / 112 CAD & Ambulance Coordination Panel (3 cols) */}
        <div className="lg:col-span-3 flex flex-col gap-space-md">
          {/* 108 / 112 CAD Hand-off Package Card */}
          {selectedIncident && (
            <div className="rounded-xl bg-surface-container/85 backdrop-blur-xl p-space-md shadow-lg flex flex-col gap-space-md">
              <div className="flex items-center justify-between">
                <h2 className="font-headline-md text-headline-md text-on-surface">
                  108 / 112 CAD Hand-off
                </h2>
                <ShieldAlert className="w-5 h-5 text-primary" />
              </div>

              <div className="p-space-sm rounded-lg bg-surface-container-high/70 flex items-center justify-between">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                  {selectedIncident.id}
                </span>
                <span
                  className={`px-space-sm py-space-xs rounded-full font-badge-label text-badge-label uppercase ${
                    selectedIncident.severity === 'critical'
                      ? 'bg-error text-on-error'
                      : 'bg-tertiary-container text-on-tertiary-container'
                  }`}
                >
                  {selectedIncident.priority}
                </span>
              </div>

              <div className="flex flex-col gap-space-sm">
                <div className="flex items-center justify-between">
                  <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
                    Assigned Units
                  </span>
                  <span className="font-telemetry-sm text-telemetry-sm text-primary">
                    Click to cycle status
                  </span>
                </div>
                {selectedIncident.units.map((unit) => (
                  <button
                    key={unit.id}
                    type="button"
                    onClick={() => handleCycleUnitStatus(unit.id)}
                    className="w-full text-left p-space-sm rounded-lg bg-surface-container-low hover:bg-surface-container-high/80 transition-colors flex flex-col gap-space-xs cursor-pointer"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        className={`font-title-sm text-title-sm ${
                          unit.primary ? 'text-primary' : 'text-on-surface'
                        }`}
                      >
                        {unit.name}
                      </span>
                      <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                        {unit.eta}
                      </span>
                    </div>
                    <span className="font-body-sm text-body-sm text-on-surface-variant">
                      {unit.detail} • Status: {unit.status}
                    </span>
                  </button>
                ))}
              </div>

              <div className="flex flex-col gap-space-xs">
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant uppercase">
                  Receiving Hospital
                </span>
                <div className="p-space-sm rounded-lg bg-secondary/15 flex items-center justify-between">
                  <span className="font-body-sm text-body-sm text-on-surface">
                    {selectedIncident.hospital.name}
                  </span>
                  <span className="font-badge-label text-badge-label text-secondary uppercase">
                    {selectedIncident.hospital.status}
                  </span>
                </div>
              </div>

              <button
                type="button"
                onClick={handleToggleGreenWave}
                className={`w-full p-space-sm rounded-lg font-telemetry-sm text-telemetry-sm flex items-center justify-between cursor-pointer transition-all ${
                  selectedIncident.greenWaveActive
                    ? 'bg-secondary/20 text-secondary'
                    : 'bg-surface-container-high text-on-surface-variant hover:text-on-surface'
                }`}
              >
                <span className="flex items-center gap-space-xs">
                  <Radio className="w-4 h-4" />
                  <span>
                    {selectedIncident.greenWaveActive
                      ? 'Green-Wave Corridor Active (6 Signals)'
                      : 'Activate Green-Wave Preemption'}
                  </span>
                </span>
                <span className="font-bold uppercase">
                  {selectedIncident.greenWaveActive ? 'ON' : 'OFF'}
                </span>
              </button>

              <div className="p-space-sm rounded-lg bg-primary-container/20 text-primary font-telemetry-sm text-telemetry-sm flex items-center gap-space-xs">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>
                  {selectedIncident.cadTransmitted
                    ? 'CAD Payload Transmitted (Simulated)'
                    : 'CAD Payload Staged (Awaiting Verify)'}
                </span>
              </div>
            </div>
          )}

          {/* Emergency Coordination Workflow Log */}
          <div className="rounded-xl bg-surface-container/85 backdrop-blur-xl p-space-md shadow-lg flex flex-col gap-space-md">
            <div className="flex items-center justify-between">
              <h2 className="font-headline-md text-headline-md text-on-surface">
                Coordination Workflow
              </h2>
              <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                LOG ({workflowLog.length})
              </span>
            </div>
            <div className="flex flex-col gap-space-sm max-h-80 overflow-y-auto pr-1">
              {workflowLog.map((entry) => {
                const dotColor =
                  entry.tone === 'secondary'
                    ? 'bg-secondary'
                    : entry.tone === 'error'
                    ? 'bg-error'
                    : 'bg-primary';
                return (
                  <div key={entry.id} className="flex items-start gap-space-sm">
                    <span className={`h-2 w-2 rounded-full ${dotColor} mt-1.5 shrink-0`} />
                    <div className="flex flex-col">
                      <span className="font-body-sm text-body-sm text-on-surface">
                        {entry.title}
                      </span>
                      <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                        {entry.meta}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
