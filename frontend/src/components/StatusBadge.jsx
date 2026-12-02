import React from 'react';

const VARIANT_MAP = {
  primary: 'bg-primary/15 text-primary border-primary/30',
  secondary: 'bg-secondary/15 text-secondary border-secondary/30',
  success: 'bg-secondary/15 text-secondary border-secondary/30',
  tertiary: 'bg-tertiary/15 text-tertiary border-tertiary/30',
  warning: 'bg-tertiary/15 text-tertiary border-tertiary/30',
  error: 'bg-error-container text-error border-error/30',
  critical: 'bg-error-container text-error border-error/30',
  neutral: 'bg-surface-container-highest text-on-surface-variant border-outline-variant/30',
};

const DOT_MAP = {
  primary: 'bg-primary',
  secondary: 'bg-secondary',
  success: 'bg-secondary',
  tertiary: 'bg-tertiary',
  warning: 'bg-tertiary',
  error: 'bg-error',
  critical: 'bg-error',
  neutral: 'bg-on-surface-variant',
};

/**
 * Status pill badge for junctions, camera nodes, severity levels, and dispatch states.
 */
export default function StatusBadge({
  children,
  label,
  variant = 'neutral',
  pulse = false,
  dot = true,
  className = '',
}) {
  const style = VARIANT_MAP[variant] || VARIANT_MAP.neutral;
  const dotColor = DOT_MAP[variant] || DOT_MAP.neutral;

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-badge-label text-badge-label px-2.5 py-0.5 rounded-full border ${style} ${className}`}
    >
      {dot && (
        <span className="relative flex h-1.5 w-1.5 shrink-0">
          {pulse && (
            <span
              className={`animate-ping absolute inline-flex h-full w-full rounded-full ${dotColor} opacity-75`}
            />
          )}
          <span className={`relative inline-flex rounded-full h-1.5 w-1.5 ${dotColor}`} />
        </span>
      )}
      {children ?? label}
    </span>
  );
}
