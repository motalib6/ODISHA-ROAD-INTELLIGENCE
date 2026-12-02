import React from 'react';
import { AlertTriangle, Bell, CheckCheck, ShieldAlert, TrafficCone, X } from 'lucide-react';
import StatusBadge from './StatusBadge';

const ICON_BY_TYPE = {
  accident: AlertTriangle,
  congestion: TrafficCone,
  emergency: ShieldAlert,
};

/**
 * Dropdown notification panel triggered from the top header bell button.
 */
export default function NotificationPanel({
  isOpen,
  onClose,
  notifications = [],
  onMarkAllRead,
  onDismiss,
}) {
  if (!isOpen) return null;

  return (
    <div className="absolute right-0 top-12 w-80 sm:w-96 rounded-xl bg-surface-container-low/95 backdrop-blur-2xl border border-outline-variant/30 shadow-2xl z-50 overflow-hidden">
      <div className="flex items-center justify-between px-space-md py-space-sm border-b border-outline-variant/20 bg-surface-container-high/50">
        <div className="flex items-center gap-2">
          <Bell className="w-4 h-4 text-primary" />
          <span className="font-title-sm text-title-sm text-on-surface">
            ICMC Telemetry Alerts
          </span>
        </div>
        <div className="flex items-center gap-2">
          {onMarkAllRead && (
            <button
              type="button"
              onClick={onMarkAllRead}
              className="inline-flex items-center gap-1 text-telemetry-sm font-telemetry-sm text-primary hover:underline"
            >
              <CheckCheck className="w-3.5 h-3.5" />
              Mark read
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high"
            aria-label="Close notifications"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="max-h-80 overflow-y-auto divide-y divide-outline-variant/15">
        {notifications.length === 0 ? (
          <div className="p-space-lg text-center text-on-surface-variant font-body-sm text-body-sm">
            All alerts acknowledged. Corridor telemetry nominal.
          </div>
        ) : (
          notifications.map((item) => {
            const Icon = ICON_BY_TYPE[item.type] || Bell;
            return (
              <div
                key={item.id}
                className={`p-space-sm px-space-md flex items-start gap-3 transition-colors ${
                  item.unread ? 'bg-primary/5' : ''
                } hover:bg-surface-container-high/40`}
              >
                <div className="mt-0.5 p-1.5 rounded-lg bg-surface-container-high text-primary shrink-0">
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-title-sm text-body-sm text-on-surface truncate">
                      {item.title}
                    </span>
                    <StatusBadge variant={item.severity || 'warning'} dot={false}>
                      {item.tag || 'ALERT'}
                    </StatusBadge>
                  </div>
                  <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5 line-clamp-2">
                    {item.message}
                  </p>
                  <div className="flex items-center justify-between mt-1.5">
                    <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
                      {item.time}
                    </span>
                    {onDismiss && (
                      <button
                        type="button"
                        onClick={() => onDismiss(item.id)}
                        className="font-telemetry-sm text-telemetry-sm text-on-surface-variant hover:text-error"
                      >
                        Dismiss
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
