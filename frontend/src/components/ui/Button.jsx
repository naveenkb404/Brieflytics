import React from 'react';

const VARIANT_CLASSES = {
  primary:
    'bg-gradient-to-r from-cyan-400 via-sky-400 to-indigo-500 text-slate-950 font-semibold shadow-[0_8px_24px_-8px_rgba(34,211,238,0.45)] hover:shadow-[0_12px_28px_-6px_rgba(56,189,248,0.55)] hover:-translate-y-0.5 active:translate-y-0',
  secondary:
    'bg-white/[0.04] text-slate-100 border border-white/12 backdrop-blur-md hover:bg-white/[0.09] hover:border-cyan-400/35 hover:-translate-y-0.5 active:translate-y-0',
  ghost:
    'bg-transparent text-slate-300 hover:text-white hover:bg-white/[0.06]',
  danger:
    'bg-rose-500/15 text-rose-300 border border-rose-500/30 hover:bg-rose-500/25 hover:border-rose-400/50',
};

const SIZE_CLASSES = {
  sm: 'px-3.5 py-2 text-xs rounded-lg gap-1.5',
  md: 'px-5 py-2.5 text-sm rounded-xl gap-2',
  lg: 'px-6 py-3.5 text-sm sm:text-base rounded-xl gap-2.5',
};

/**
 * Reusable Button with smooth micro-interactions and consistent variants.
 */
export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  icon: Icon,
  rightIcon: RightIcon,
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center font-medium transition-all duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#060914] disabled:opacity-50 disabled:pointer-events-none cursor-pointer ${
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary
      } ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${className}`}
      {...props}
    >
      {Icon && <Icon className="h-4 w-4 shrink-0" />}
      <span>{children}</span>
      {RightIcon && (
        <RightIcon className="h-4 w-4 shrink-0 transition-transform duration-200 group-hover:translate-x-0.5" />
      )}
    </button>
  );
}
