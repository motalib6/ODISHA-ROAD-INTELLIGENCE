import React from 'react';

/**
 * Dynamic Demo Simulation Notice Banner matching Stitch pilot UI.
 */
export default function DemoBanner({
  hubLabel = 'STATE OPS HUB #07',
  seedLabel = 'SEED: BBS-SYNTH-92',
  className = '',
}) {
  return (
    <div
      className={`relative overflow-hidden rounded-xl bg-surface-container-high/90 backdrop-blur-xl border border-outline-variant/20 p-space-sm mb-space-md shadow-lg ${className}`}
    >
      <div className="absolute -right-12 -top-12 w-48 h-48 bg-primary/10 rounded-full blur-3xl pointer-events-none" />
      <div className="flex flex-wrap items-center justify-between gap-space-sm relative z-10">
        <div className="flex items-center gap-space-sm">
          <span className="relative flex h-3 w-3 shrink-0">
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
            {hubLabel}
          </span>
          <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
            {seedLabel}
          </span>
        </div>
      </div>
    </div>
  );
}
