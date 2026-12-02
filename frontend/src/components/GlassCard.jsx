import React from 'react';

const ACCENT_CLASSES = {
  primary: 'via-primary opacity-80',
  secondary: 'via-secondary opacity-80',
  tertiary: 'via-tertiary opacity-80',
  error: 'via-error opacity-100',
  none: 'hidden',
};

/**
 * Liquid frosted glass card matching the Stitch command-center design system.
 */
export default function GlassCard({
  children,
  accent = 'none',
  className = '',
  hoverable = false,
  onClick,
}) {
  const accentClass = ACCENT_CLASSES[accent] || ACCENT_CLASSES.none;

  return (
    <div
      onClick={onClick}
      className={`relative overflow-hidden rounded-xl bg-surface-container/70 backdrop-blur-xl border border-outline-variant/20 shadow-xl transition-all ${
        hoverable ? 'hover:bg-surface-container/90 cursor-pointer' : ''
      } ${className}`}
    >
      {accent !== 'none' && (
        <div
          className={`absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent ${accentClass} to-transparent pointer-events-none`}
        />
      )}
      {children}
    </div>
  );
}
