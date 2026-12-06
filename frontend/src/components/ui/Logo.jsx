import React from 'react';

/**
 * Brieflytics brand mark used across navigation, sidebar, footer, and sign-in.
 */
export function Logo({ showTagline = false, size = 'md' }) {
  const iconSizes = {
    sm: 'h-8 w-8',
    md: 'h-9 w-9',
    lg: 'h-11 w-11',
  };

  const textSizes = {
    sm: 'text-base',
    md: 'text-lg',
    lg: 'text-xl',
  };

  return (
    <div className="inline-flex items-center gap-2.5 group select-none">
      <div
        className={`${iconSizes[size]} relative flex items-center justify-center transition-transform duration-300 group-hover:scale-105`}
      >
        <svg
          viewBox="0 0 100 100"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="h-full w-full drop-shadow-[0_4px_12px_rgba(16,185,129,0.22)]"
        >
          <defs>
            <linearGradient
              id="brieflyticsLogoGrad"
              x1="12"
              y1="88"
              x2="88"
              y2="12"
              gradientUnits="userSpaceOnUse"
            >
              <stop offset="0%" stopColor="#034ea2" />
              <stop offset="48%" stopColor="#0083b0" />
              <stop offset="100%" stopColor="#00c48c" />
            </linearGradient>
          </defs>

          {/* Left rising bar 1 */}
          <path
            d="M14 48 L29 42 V72 L14 86 Z"
            fill="url(#brieflyticsLogoGrad)"
          />
          {/* Middle rising bar 2 */}
          <path
            d="M34 32 L49 26 V53 L34 67 Z"
            fill="url(#brieflyticsLogoGrad)"
          />
          {/* Right rising bar 3 base */}
          <path
            d="M54 22 L66 17 V37 L54 48 Z"
            fill="url(#brieflyticsLogoGrad)"
          />

          {/* Diagonal upward arrow */}
          <path
            d="M14 90 L70 32 L63 25 L88 14 L82 40 L76 34 L24 90 Z"
            fill="url(#brieflyticsLogoGrad)"
          />

          {/* Stylized B outer curve */}
          <path
            d="M40 90 L55 75 C67 75 74 68 74 59 C74 51 67 45 56 45 L62 39 C75 39 84 48 84 59 C84 76 70 90 50 90 H40 Z"
            fill="url(#brieflyticsLogoGrad)"
          />
          {/* Upper B lobe */}
          <path
            d="M72 45 C80 41 85 34 83 25 L75 33 C75 38 71 42 66 44 Z"
            fill="url(#brieflyticsLogoGrad)"
          />

          {/* Inner circle dot */}
          <circle cx="63" cy="62" r="6" fill="url(#brieflyticsLogoGrad)" />
        </svg>
      </div>

      <div className="flex flex-col">
        <span className={`${textSizes[size]} font-semibold tracking-tight text-white`}>
          Brief<span className="bg-gradient-to-r from-cyan-300 via-sky-300 to-emerald-400 bg-clip-text text-transparent">lytics</span>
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
