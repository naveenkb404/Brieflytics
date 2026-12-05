import React from 'react';

/**
 * Reusable glassmorphic textarea for pasting unstructured client requests or editing briefs.
 */
export function Textarea({
  label,
  hint,
  error,
  rows = 4,
  className = '',
  id,
  ...props
}) {
  const textareaId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

  return (
    <div className="w-full space-y-1.5">
      {label && (
        <label
          htmlFor={textareaId}
          className="block text-xs font-medium uppercase tracking-wider text-slate-300"
        >
          {label}
        </label>
      )}
      <textarea
        id={textareaId}
        rows={rows}
        className={`w-full rounded-xl border bg-white/[0.04] px-3.5 py-2.5 text-sm leading-relaxed text-slate-100 placeholder-slate-500 backdrop-blur-md transition-all duration-200 focus:border-cyan-400/60 focus:bg-white/[0.06] focus:outline-none focus:ring-2 focus:ring-cyan-400/20 ${
          error ? 'border-rose-500/60 focus:border-rose-400 focus:ring-rose-400/20' : 'border-white/10'
        } ${className}`}
        {...props}
      />
      {error ? (
        <p className="text-xs text-rose-400">{error}</p>
      ) : hint ? (
        <p className="text-xs text-slate-400">{hint}</p>
      ) : null}
    </div>
  );
}
