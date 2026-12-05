import React from 'react';

/**
 * Reusable glassmorphic text input with label and validation support.
 */
export function Input({
  label,
  hint,
  error,
  icon: Icon,
  className = '',
  id,
  ...props
}) {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

  return (
    <div className="w-full space-y-1.5">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-xs font-medium uppercase tracking-wider text-slate-300"
        >
          {label}
        </label>
      )}
      <div className="relative">
        {Icon && (
          <Icon className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        )}
        <input
          id={inputId}
          className={`w-full rounded-xl border bg-white/[0.04] px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 backdrop-blur-md transition-all duration-200 focus:border-cyan-400/60 focus:bg-white/[0.06] focus:outline-none focus:ring-2 focus:ring-cyan-400/20 ${
            Icon ? 'pl-10' : ''
          } ${
            error ? 'border-rose-500/60 focus:border-rose-400 focus:ring-rose-400/20' : 'border-white/10'
          } ${className}`}
          {...props}
        />
      </div>
      {error ? (
        <p className="text-xs text-rose-400">{error}</p>
      ) : hint ? (
        <p className="text-xs text-slate-400">{hint}</p>
      ) : null}
    </div>
  );
}
