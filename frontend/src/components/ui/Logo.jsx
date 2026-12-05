import React from 'react';

/**
 * BriefReady brand mark used across navigation, sidebar, and footer.
 */
export function Logo({ showTagline = false, size = 'md' }) {
  const iconSizes = {
    sm: 'h-7 w-7 rounded-lg',
    md: 'h-8 w-8 rounded-xl',
    lg: 'h-10 w-10 rounded-xl',
  };

  const textSizes = {
    sm: 'text-base',
    md: 'text-lg',
    lg: 'text-xl',
  };

  return (
    <div className="inline-flex items-center gap-2.5 group select-none">
      <div
        className={`${iconSizes[size]} relative flex items-center justify-center bg-gradient-to-br from-cyan-400 to-indigo-600 p-[1px] shadow-sm transition-transform duration-300 group-hover:scale-105`}
      >
        <div className="flex h-full w-full items-center justify-center rounded-[inherit] bg-[#0a1022]/90">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            className="h-4 w-4 text-cyan-300 transition-transform duration-300 group-hover:rotate-3"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
            <path d="m9 15 2 2 4-4" className="text-emerald-400" stroke="currentColor" />
          </svg>
        </div>
      </div>
      <div className="flex flex-col">
        <span className={`${textSizes[size]} font-semibold tracking-tight text-white`}>
          Brief<span className="bg-gradient-to-r from-cyan-300 via-sky-300 to-violet-400 bg-clip-text text-transparent">lytics</span>
        </span>
        {showTagline && (
          <span className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-400">
            BriefReady Platform
          </span>
        )}
      </div>
    </div>
  );
}
