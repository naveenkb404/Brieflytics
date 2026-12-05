import React from 'react';

/**
 * Reusable page header with optional eyebrow tagline, title, description, and action slot.
 */
export function PageHeader({ eyebrow, title, description, actions, className = '' }) {
  return (
    <div
      className={`flex flex-col gap-4 border-b border-white/[0.08] pb-6 sm:flex-row sm:items-end sm:justify-between ${className}`}
    >
      <div className="space-y-2 max-w-2xl">
        {eyebrow && (
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-400">
            {eyebrow}
          </p>
        )}
        <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
          {title}
        </h1>
        {description && (
          <p className="text-sm leading-relaxed text-slate-400 sm:text-base">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-3">{actions}</div>}
    </div>
  );
}
