import React from 'react';
import { Activity, Camera, Eye, Maximize2 } from 'lucide-react';
import StatusBadge from './StatusBadge';

/**
 * Reusable AI camera feed card displaying node status, FPS, vehicle count, and inspection trigger.
 */
export default function CameraFeedCard({
  camera,
  isSelected = false,
  onSelect,
  className = '',
}) {
  const statusVariant =
    camera.status === 'ONLINE' || camera.status === 'ACTIVE'
      ? 'secondary'
      : camera.status === 'DEGRADED' || camera.status === 'WARNING'
      ? 'tertiary'
      : 'error';

  return (
    <div
      onClick={() => onSelect && onSelect(camera)}
      className={`group relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl border transition-all ${
        isSelected
          ? 'border-primary ring-1 ring-primary/50 shadow-lg shadow-primary/10'
          : 'border-outline-variant/20 hover:border-primary/40'
      } ${onSelect ? 'cursor-pointer' : ''} ${className}`}
    >
      {/* Simulated video viewport */}
      <div className="relative h-36 bg-surface-container-lowest p-space-sm flex flex-col justify-between overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-tr from-primary/10 via-transparent to-secondary/10 opacity-60 pointer-events-none" />
        <div className="flex items-center justify-between relative z-10">
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-surface-container-high/85 font-telemetry-sm text-telemetry-sm text-primary">
            <Camera className="w-3 h-3" />
            {camera.id}
          </span>
          <StatusBadge variant={statusVariant} pulse={statusVariant === 'secondary'}>
            {camera.status || 'ONLINE'}
          </StatusBadge>
        </div>

        <div className="relative z-10 flex items-center justify-center">
          <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-surface-container/80 border border-outline-variant/20 text-on-surface-variant font-telemetry-sm text-telemetry-sm">
            <Activity className="w-3.5 h-3.5 text-secondary" />
            <span>{camera.fps || 30} FPS • {camera.latency || '18ms'}</span>
          </div>
        </div>

        <div className="flex items-center justify-between relative z-10 font-telemetry-sm text-telemetry-sm text-on-surface-variant">
          <span>{camera.model || 'YOLOv8-Traffic'}</span>
          {onSelect && (
            <span className="inline-flex items-center gap-1 text-primary opacity-80 group-hover:opacity-100">
              <Maximize2 className="w-3 h-3" />
              Inspect
            </span>
          )}
        </div>
      </div>

      {/* Card Footer */}
      <div className="p-space-sm px-space-md space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-title-sm text-title-sm text-on-surface truncate">
            {camera.name || camera.junction}
          </h3>
          <span className="inline-flex items-center gap-1 font-telemetry-sm text-telemetry-sm text-secondary shrink-0">
            <Eye className="w-3.5 h-3.5" />
            {camera.vehiclesPerMin ?? 42}/m
          </span>
        </div>
        <p className="font-body-sm text-body-sm text-on-surface-variant truncate">
          {camera.corridor || 'Bhubaneswar Smart Pilot'}
        </p>
      </div>
    </div>
  );
}
