import React from 'react';

const BADGE_VARIANTS = {
  neutral: 'bg-white/[0.06] text-slate-300 border-white/10',
  cyan: 'bg-cyan-500/10 text-cyan-300 border-cyan-400/25',
  indigo: 'bg-indigo-500/10 text-indigo-300 border-indigo-400/25',
  emerald: 'bg-emerald-500/10 text-emerald-300 border-emerald-400/25',
  amber: 'bg-amber-500/10 text-amber-300 border-amber-400/25',
  rose: 'bg-rose-500/10 text-rose-300 border-rose-400/25',
};

/**
 * General-purpose pill badge.
 */
export function Badge({ children, variant = 'neutral', className = '', icon: Icon }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide transition-colors duration-200 ${
        BADGE_VARIANTS[variant] || BADGE_VARIANTS.neutral
      } ${className}`}
    >
      {Icon && <Icon className="h-3.5 w-3.5 shrink-0" />}
      {children}
    </span>
  );
}
