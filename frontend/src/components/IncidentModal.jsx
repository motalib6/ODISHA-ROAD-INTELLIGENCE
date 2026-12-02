import React from 'react';
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Clock,
  MapPin,
  ShieldAlert,
  X,
  XCircle,
} from 'lucide-react';
import StatusBadge from './StatusBadge';

/**
 * Modal dialog for inspecting AI-detected accident / incident candidate details
 * and executing operator verification, rejection, or 108/112 dispatch.
 */
export default function IncidentModal({
  incident,
  isOpen = true,
  onClose,
  onVerify,
  onReject,
  onDispatch,
}) {
  if (!isOpen || !incident) return null;

  const severityVariant =
    incident.severity === 'CRITICAL' || incident.severity === 'HIGH'
      ? 'error'
      : incident.severity === 'MODERATE' || incident.severity === 'MEDIUM'
      ? 'tertiary'
      : 'secondary';

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-surface-container-lowest/80 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
    >
      <div className="relative w-full max-w-2xl rounded-2xl bg-surface-container border border-outline-variant/30 shadow-2xl overflow-hidden">
        <div className="h-1 w-full bg-gradient-to-r from-error via-tertiary to-primary" />

        <div className="flex items-center justify-between px-space-lg py-space-md border-b border-outline-variant/20">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-error-container text-error">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-headline-md text-headline-md text-on-surface">
                  {incident.title || `Incident #${incident.id}`}
                </h2>
                <StatusBadge variant={severityVariant} pulse>
                  {incident.severity || 'HIGH'}
                </StatusBadge>
              </div>
              <p className="font-telemetry-sm text-telemetry-sm text-on-surface-variant mt-0.5">
                ID: {incident.id} • Status: {(incident.status || 'PENDING').toUpperCase()}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-space-lg space-y-space-md">
          {/* Simulated AI Camera Frame */}
          <div className="relative rounded-xl bg-surface-container-lowest border border-outline-variant/20 h-48 flex flex-col justify-between p-space-md overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-error/10 pointer-events-none" />
            <div className="flex items-center justify-between relative z-10">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-surface-container-high/90 font-telemetry-sm text-telemetry-sm text-primary">
                <Camera className="w-3.5 h-3.5" />
                {incident.cameraId || 'CAM-BBS-042'}
              </span>
              <span className="px-2.5 py-1 rounded-md bg-error-container/90 font-telemetry-sm text-telemetry-sm text-error">
                AI Confidence: {incident.confidence ?? 94.6}%
              </span>
            </div>

            <div className="relative z-10 flex items-center justify-center">
              <div className="border-2 border-dashed border-error/70 rounded-lg px-6 py-3 bg-error/5 text-center">
                <span className="font-telemetry-sm text-telemetry-sm text-error uppercase block">
                  Bounding Box: {incident.detectionType || 'Collision / Vehicle Stall'}
                </span>
                <span className="font-body-sm text-body-sm text-on-surface-variant">
                  {incident.vehiclesInvolved || '2 Vehicles Detected in Lane 2'}
                </span>
              </div>
            </div>

            <div className="flex items-center justify-between relative z-10 font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <span>SYNTHETIC TELEMETRY FRAME</span>
              <span>{incident.timestamp || 'Just now'}</span>
            </div>
          </div>

          {/* Metadata Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-sm">
            <div className="p-space-sm rounded-xl bg-surface-container-low border border-outline-variant/15 flex items-center gap-2.5">
              <MapPin className="w-4 h-4 text-primary shrink-0" />
              <div>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant block">
                  LOCATION
                </span>
                <span className="font-title-sm text-body-md text-on-surface">
                  {incident.location || 'Rasulgarh Square, NH-16'}
                </span>
              </div>
            </div>
            <div className="p-space-sm rounded-xl bg-surface-container-low border border-outline-variant/15 flex items-center gap-2.5">
              <Clock className="w-4 h-4 text-tertiary shrink-0" />
              <div>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant block">
                  DETECTED AT
                </span>
                <span className="font-title-sm text-body-md text-on-surface">
                  {incident.timestamp || '02 Dec 2026 • 07:10 IST'}
                </span>
              </div>
            </div>
          </div>

          {incident.description && (
            <p className="font-body-md text-body-md text-on-surface-variant bg-surface-container-low/60 p-space-sm rounded-xl border border-outline-variant/15">
              {incident.description}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-space-sm px-space-lg py-space-md bg-surface-container-low/70 border-t border-outline-variant/20">
          {onReject && (
            <button
              type="button"
              onClick={() => onReject(incident.id)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-surface-container-high text-on-surface-variant hover:text-error hover:bg-error-container/40 font-title-sm text-body-sm transition-colors"
            >
              <XCircle className="w-4 h-4" />
              Reject False Positive
            </button>
          )}
          {onVerify && (
            <button
              type="button"
              onClick={() => onVerify(incident.id)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-secondary-container text-on-secondary-container hover:opacity-90 font-title-sm text-body-sm transition-opacity"
            >
              <CheckCircle2 className="w-4 h-4" />
              Verify Incident
            </button>
          )}
          {onDispatch && (
            <button
              type="button"
              onClick={() => onDispatch(incident.id)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-error text-on-error hover:opacity-90 font-title-sm text-body-sm transition-opacity"
            >
              <ShieldAlert className="w-4 h-4" />
              Dispatch 108 / 112
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
