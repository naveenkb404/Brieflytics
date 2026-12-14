import React, { useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Check } from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';

const TILE_LABELS = {
  analytics: 'Scope Clarity Index • 68% Confirmed',
  insight: 'Evidence-Linked Insights • Zero Guesswork',
  workflow: 'Brieflytics Flow • Request to Deliverables',
};

/**
 * Interactive 3D-perspective glass tile with cursor-tracked tilt and specular sheen.
 */
function Glass3DTile({
  children,
  className = '',
  baseTransform = '',
  hoverTransform = '',
  isActive,
  isLight = false,
  onActivate,
  ariaLabel,
}) {
  const cardRef = useRef(null);
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, gx: 50, gy: 50, hovered: false });

  const handleMouseMove = (e) => {
    const el = cardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;
    const ry = (x - 0.5) * 20;
    const rx = (0.5 - y) * 20;
    setTilt({ rx, ry, gx: x * 100, gy: y * 100, hovered: true });
  };

  const handleMouseLeave = () => {
    setTilt({ rx: 0, ry: 0, gx: 50, gy: 50, hovered: false });
  };

  return (
    <button
      ref={cardRef}
      type="button"
      aria-label={ariaLabel}
      onMouseEnter={() => {
        onActivate();
        setTilt((prev) => ({ ...prev, hovered: true }));
      }}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={onActivate}
      style={{
        transformStyle: 'preserve-3d',
        transform: tilt.hovered
          ? `${hoverTransform} rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg) translateZ(28px) scale(1.06)`
          : baseTransform,
      }}
      className={`hero-3d-tile group absolute cursor-pointer rounded-[28px] text-left transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] focus:outline-none ${className}`}
    >
      {/* 3D Extruded Glass Edge & Specular Rim */}
      <div
        className="pointer-events-none absolute inset-0 rounded-[28px] transition-opacity duration-500"
        style={{
          background: isLight
            ? `radial-gradient(circle at ${tilt.gx}% ${tilt.gy}%, rgba(255,255,255,0.85) 0%, rgba(99,102,241,0.12) 42%, transparent 74%)`
            : `radial-gradient(circle at ${tilt.gx}% ${tilt.gy}%, rgba(255,255,255,0.28) 0%, rgba(167,139,250,0.12) 38%, transparent 72%)`,
          opacity: tilt.hovered || isActive ? 1 : 0.45,
        }}
      />

      {/* Inner Content */}
      <div
        className="relative flex h-full w-full flex-col items-center justify-center p-5"
        style={{ transform: 'translateZ(24px)' }}
      >
        {children}
      </div>
    </button>
  );
}

export function HeroSection() {
  const { theme } = useTheme();
  const isLight = theme === 'light';
  const [activeTile, setActiveTile] = useState('analytics');
  const [stageParallax, setStageParallax] = useState({ x: 0, y: 0 });

  const handleStageMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width - 0.5) * 14;
    const y = ((e.clientY - rect.top) / rect.height - 0.5) * 14;
    setStageParallax({ x, y });
  };

  const handleStageLeave = () => {
    setStageParallax({ x: 0, y: 0 });
  };

  return (
    <section
      onMouseMove={handleStageMove}
      onMouseLeave={handleStageLeave}
      className={`relative overflow-hidden border-b pt-16 pb-20 sm:pt-24 sm:pb-28 lg:pt-28 lg:pb-32 ${
        isLight
          ? 'border-slate-200/80 bg-gradient-to-b from-[#f8fafc] via-[#f1f5f9] to-[#eef2ff]'
          : 'border-white/[0.06] bg-[#060711]'
      }`}
    >
      {/* Sweeping Luminous Mesh & Dotted Wave matching reference */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        {/* Deep ambient violet/cyan pools */}
        <div
          className={`absolute -left-24 bottom-8 h-96 w-96 rounded-full blur-[110px] transition-transform duration-700 ease-out ${
            isLight ? 'bg-violet-400/20' : 'bg-violet-700/15'
          }`}
          style={{ transform: `translate(${stageParallax.x * 0.8}px, ${stageParallax.y * 0.8}px)` }}
        />
        <div
          className={`absolute right-8 top-12 h-[460px] w-[460px] rounded-full blur-[120px] transition-transform duration-700 ease-out ${
            isLight ? 'bg-indigo-400/20' : 'bg-indigo-600/15'
          }`}
          style={{ transform: `translate(${-stageParallax.x}px, ${-stageParallax.y}px)` }}
        />
        <div
          className={`absolute right-1/4 bottom-0 h-80 w-80 rounded-full blur-[100px] ${
            isLight ? 'bg-cyan-400/15' : 'bg-cyan-500/12'
          }`}
        />

        {/* Sweeping Wave + Particle Dotted Ribbons */}
        <svg
          className="absolute bottom-0 left-0 h-[440px] w-full opacity-80"
          viewBox="0 0 1440 440"
          fill="none"
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id="waveRibbonA" x1="0" y1="0" x2="1440" y2="0" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#8b5cf6" stopOpacity="0.06" />
              <stop offset="28%" stopColor="#a855f7" stopOpacity="0.45" />
              <stop offset="58%" stopColor="#2dd4bf" stopOpacity="0.55" />
              <stop offset="88%" stopColor="#6366f1" stopOpacity="0.38" />
              <stop offset="100%" stopColor="#22d3ee" stopOpacity="0.1" />
            </linearGradient>
            <linearGradient id="waveRibbonB" x1="0" y1="0" x2="1440" y2="0" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.04" />
              <stop offset="40%" stopColor="#38bdf8" stopOpacity="0.35" />
              <stop offset="75%" stopColor="#8b5cf6" stopOpacity="0.42" />
              <stop offset="100%" stopColor="#6366f1" stopOpacity="0.08" />
            </linearGradient>
          </defs>

          {/* Soft filled wave glow */}
          <path
            d="M-80 265 C 240 165, 580 390, 960 285 C 1220 210, 1360 270, 1520 230 L1520 440 L-80 440 Z"
            fill="url(#waveRibbonA)"
            fillOpacity="0.08"
          />

          {/* Dotted particle wave strands */}
          {[0, 10, 20, 32, 44].map((offset, idx) => (
            <path
              key={offset}
              d={`M-80 ${265 + offset} C ${240 + idx * 14} ${165 + offset}, ${580 - idx * 10} ${
                390 + offset * 0.6
              }, ${960 + idx * 8} ${285 + offset * 0.5} C 1220 ${210 + offset * 0.4}, 1360 ${
                270 + offset * 0.3
              }, 1520 ${230 + offset * 0.3}`}
              stroke={idx % 2 === 0 ? 'url(#waveRibbonA)' : 'url(#waveRibbonB)'}
              strokeWidth={idx === 0 ? '1.6' : '1.15'}
              strokeDasharray={idx === 0 ? undefined : '2 6'}
              strokeLinecap="round"
            />
          ))}
        </svg>
      </div>

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid items-center gap-14 lg:grid-cols-12 lg:gap-8">
          {/* Left Column: Exact Hierarchy & Colour Feel */}
          <div className="lg:col-span-6 space-y-6">
            <h1 className="text-4xl font-bold tracking-[-0.025em] text-white sm:text-5xl lg:text-[3.65rem] lg:leading-[1.08]">
              Every Project{' '}
              <span
                className={`bg-clip-text text-transparent ${
                  isLight
                    ? 'bg-gradient-to-r from-teal-600 via-blue-600 to-violet-600'
                    : 'bg-gradient-to-r from-[#5eead4] via-[#60a5fa] to-[#8b5cf6]'
                }`}
              >
                Starts
              </span>
              <br />
              With Clarity.
            </h1>

            <p className="max-w-lg text-sm leading-relaxed text-slate-300/85 sm:text-base">
              Turn unclear client requests into structured project briefs with Brieflytics. Know
              what is agreed, identify what is missing and align before you build.
            </p>

            {/* Primary & Secondary CTAs matching reference */}
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link to="/workspace">
                <button
                  type="button"
                  className="group relative inline-flex cursor-pointer items-center justify-center overflow-hidden rounded-xl bg-gradient-to-r from-[#5eead4] via-[#60a5fa] to-[#8b5cf6] px-7 py-3.5 text-sm font-semibold text-[#060711] shadow-[0_10px_30px_-8px_rgba(96,165,250,0.55)] transition-all duration-300 ease-out hover:-translate-y-0.5 hover:shadow-[0_18px_38px_-6px_rgba(139,92,246,0.65)] active:translate-y-0 sm:text-base"
                >
                  <span className="pointer-events-none absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/35 to-transparent transition-transform duration-700 group-hover:translate-x-full" />
                  <span className="relative">Start Building Your Brief</span>
                </button>
              </Link>

              <a href="#workflow">
                <button
                  type="button"
                  className={`group inline-flex cursor-pointer items-center gap-2 rounded-xl border px-6 py-3.5 text-sm font-medium backdrop-blur-md transition-all duration-300 ease-out hover:-translate-y-0.5 sm:text-base ${
                    isLight
                      ? 'border-slate-300/90 bg-white/90 text-slate-800 shadow-sm hover:border-indigo-400 hover:bg-white hover:text-slate-950 hover:shadow-[0_12px_24px_-10px_rgba(79,70,229,0.2)]'
                      : 'border-white/15 bg-[#0c1021]/80 text-slate-200 hover:border-indigo-400/50 hover:bg-[#131936]/90 hover:text-white hover:shadow-[0_12px_28px_-10px_rgba(99,102,241,0.35)]'
                  }`}
                >
                  <span>Explore How It Works</span>
                  <ArrowRight
                    className={`h-4 w-4 transition-transform duration-300 group-hover:translate-x-1 ${
                      isLight
                        ? 'text-slate-500 group-hover:text-indigo-600'
                        : 'text-slate-400 group-hover:text-cyan-300'
                    }`}
                  />
                </button>
              </a>
            </div>

            {/* Trust Lines matching reference */}
            <div className="space-y-2 pt-3 text-xs text-slate-400 sm:text-[13px]">
              <div className="flex items-center gap-2.5">
                <Check className={`h-3.5 w-3.5 ${isLight ? 'text-teal-600' : 'text-[#5eead4]'}`} />
                <span>Evidence-backed Confirmed, Unclear &amp; Missing triage</span>
              </div>
              <div className="flex items-center gap-2.5">
                <Check className={`h-3.5 w-3.5 ${isLight ? 'text-indigo-600' : 'text-[#818cf8]'}`} />
                <span>Editable deliverables &amp; prioritized client questions</span>
              </div>
              <div className="flex items-center gap-2.5 pt-2 text-xs text-slate-400">
                <span className="inline-flex items-center gap-1">
                  <span className="h-2 w-2 rounded-full bg-emerald-400" />
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span className="h-2 w-2 rounded-full bg-violet-400" />
                  <span className="h-2 w-2 rounded-full bg-cyan-400" />
                </span>
                <span>Built for modern agencies, studios &amp; product teams</span>
              </div>
            </div>
          </div>

          {/* Right Column: True 3D Interactive Glassmorphic Tile Cluster */}
          <div className="lg:col-span-6">
            <div
              className="relative mx-auto flex h-[400px] max-w-[540px] items-center justify-center sm:h-[450px]"
              style={{
                perspective: '1200px',
                transformStyle: 'preserve-3d',
              }}
            >
              {/* Floating Interactive Readout Pill */}
              <div
                className={`pointer-events-none absolute -top-2 left-1/2 z-30 -translate-x-1/2 whitespace-nowrap rounded-full border px-4 py-1.5 text-xs font-medium backdrop-blur-xl transition-all duration-300 ${
                  isLight
                    ? 'border-indigo-200/90 bg-white/95 text-indigo-950 shadow-[0_10px_28px_-8px_rgba(79,70,229,0.2)]'
                    : 'border-violet-300/20 bg-[#0d1024]/85 text-indigo-100 shadow-[0_10px_30px_-8px_rgba(139,92,246,0.45)]'
                }`}
              >
                {TILE_LABELS[activeTile]}
              </div>

              {/* 3D Stage Container with subtle mouse parallax */}
              <div
                className="relative h-full w-full transition-transform duration-500 ease-out"
                style={{
                  transformStyle: 'preserve-3d',
                  transform: `rotateX(${-stageParallax.y * 0.35}deg) rotateY(${stageParallax.x * 0.35}deg)`,
                }}
              >
                {/* TILE 1 (Top-Right): Glowing Insight / Lightbulb 3D Glass Tile */}
                <Glass3DTile
                  ariaLabel="Evidence-Linked Insights"
                  isActive={activeTile === 'insight'}
                  isLight={isLight}
                  onActivate={() => setActiveTile('insight')}
                  baseTransform="rotateX(14deg) rotateY(-16deg) rotateZ(7deg)"
                  hoverTransform="rotateZ(3deg)"
                  className={`right-3 top-6 z-10 h-44 w-52 sm:right-6 sm:top-5 sm:h-48 sm:w-56 border ${
                    isLight
                      ? 'border-violet-200/90 bg-gradient-to-br from-white/95 via-violet-50/90 to-indigo-100/85 shadow-[inset_1.5px_1.5px_0_rgba(255,255,255,0.95),inset_-2px_-2px_12px_rgba(139,92,246,0.14),0_24px_44px_-16px_rgba(79,70,229,0.22)]'
                      : 'border-violet-300/30 bg-gradient-to-br from-violet-500/35 via-[#1c1646]/80 to-[#0e0c26]/90 shadow-[inset_1px_1px_0_rgba(255,255,255,0.35),inset_-2px_-2px_12px_rgba(139,92,246,0.25),0_28px_50px_-15px_rgba(0,0,0,0.85),0_0_40px_-12px_rgba(139,92,246,0.35)]'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    {/* Small secondary brain/spark node */}
                    <div
                      className={`flex h-10 w-10 items-center justify-center rounded-full border ${
                        isLight
                          ? 'border-violet-300 bg-violet-100/80 shadow-[0_6px_14px_rgba(139,92,246,0.18)]'
                          : 'border-violet-200/30 bg-violet-400/15 shadow-[0_0_20px_rgba(167,139,250,0.4)]'
                      }`}
                    >
                      <svg
                        viewBox="0 0 24 24"
                        className={`h-5 w-5 ${isLight ? 'text-violet-700' : 'text-violet-200'}`}
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                      >
                        <circle cx="12" cy="12" r="3" />
                        <path d="M12 3v3m0 12v3M3 12h3m12 0h3" strokeLinecap="round" />
                      </svg>
                    </div>
                    {/* Glowing 3D Lightbulb SVG */}
                    <svg
                      viewBox="0 0 64 64"
                      className={`h-24 w-24 transition-transform duration-300 group-hover:scale-110 ${
                        isLight
                          ? 'text-violet-700 drop-shadow-[0_8px_16px_rgba(124,58,237,0.22)]'
                          : 'text-violet-100 drop-shadow-[0_0_18px_rgba(167,139,250,0.85)]'
                      }`}
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2.4"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <path d="M22 42c0-5-7-9-7-18a17 17 0 1 1 34 0c0 9-7 13-7 18" />
                      <path d="M24 48h16M26 54h12" />
                      <path
                        d="M26 24c2-4 10-4 12 0s-4 8-6 12"
                        stroke={isLight ? '#4f46e5' : '#c4b5fd'}
                      />
                    </svg>
                  </div>
                </Glass3DTile>

                {/* TILE 2 (Mid-Left Foreground): 3D Frosted Bar Chart Tile */}
                <Glass3DTile
                  ariaLabel="Scope Clarity Index"
                  isActive={activeTile === 'analytics'}
                  isLight={isLight}
                  onActivate={() => setActiveTile('analytics')}
                  baseTransform="rotateX(10deg) rotateY(16deg) rotateZ(-9deg)"
                  hoverTransform="rotateZ(-3deg)"
                  className={`left-1 top-24 z-20 h-48 w-48 sm:left-4 sm:top-24 sm:h-52 sm:w-52 border ${
                    isLight
                      ? 'border-indigo-200/90 bg-gradient-to-br from-white/95 via-indigo-50/90 to-cyan-100/80 shadow-[inset_1.5px_1.5px_0_rgba(255,255,255,0.95),inset_-2px_-2px_14px_rgba(79,70,229,0.14),0_28px_48px_-14px_rgba(79,70,229,0.24)]'
                      : 'border-purple-200/40 bg-gradient-to-br from-[#c4b5fd]/40 via-[#6366f1]/30 to-[#141636]/85 shadow-[inset_1.5px_1.5px_0_rgba(255,255,255,0.5),inset_-2px_-2px_14px_rgba(99,102,241,0.3),0_32px_60px_-14px_rgba(0,0,0,0.9),0_0_45px_-10px_rgba(167,139,250,0.45)]'
                  }`}
                >
                  {/* 5 Crisp 3D Bar Columns matching reference */}
                  <div className="flex h-28 w-full items-end justify-center gap-2.5 px-2">
                    <div
                      className={`h-[22%] w-5 rounded-t-md transition-all duration-300 group-hover:h-[32%] ${
                        isLight
                          ? 'bg-gradient-to-b from-indigo-400 to-indigo-600 shadow-sm'
                          : 'bg-gradient-to-b from-indigo-100/95 to-indigo-400/60 shadow-[0_0_16px_rgba(199,210,254,0.45)]'
                      }`}
                    />
                    <div
                      className={`h-[70%] w-5 rounded-t-md transition-all duration-300 group-hover:h-[82%] ${
                        isLight
                          ? 'bg-gradient-to-b from-violet-500 to-indigo-600 shadow-md'
                          : 'bg-gradient-to-b from-white to-indigo-300/75 shadow-[0_0_20px_rgba(199,210,254,0.55)]'
                      }`}
                    />
                    <div
                      className={`h-[92%] w-5 rounded-t-md transition-all duration-300 group-hover:h-full ${
                        isLight
                          ? 'bg-gradient-to-b from-cyan-500 via-blue-600 to-indigo-700 shadow-md'
                          : 'bg-gradient-to-b from-white via-cyan-100 to-indigo-300/80 shadow-[0_0_24px_rgba(165,243,252,0.6)]'
                      }`}
                    />
                    <div
                      className={`h-[58%] w-5 rounded-t-md transition-all duration-300 group-hover:h-[68%] ${
                        isLight
                          ? 'bg-gradient-to-b from-indigo-400 to-violet-600 shadow-sm'
                          : 'bg-gradient-to-b from-indigo-100/90 to-indigo-400/55 shadow-[0_0_16px_rgba(165,180,252,0.45)]'
                      }`}
                    />
                    <div
                      className={`h-[38%] w-5 rounded-t-md transition-all duration-300 group-hover:h-[48%] ${
                        isLight
                          ? 'bg-gradient-to-b from-sky-400 to-indigo-500 shadow-sm'
                          : 'bg-gradient-to-b from-indigo-200/80 to-indigo-500/50'
                      }`}
                    />
                  </div>
                </Glass3DTile>

                {/* TILE 3 (Bottom-Right): Connected Workflow Path 3D Glass Tile */}
                <Glass3DTile
                  ariaLabel="Brieflytics Flow"
                  isActive={activeTile === 'workflow'}
                  isLight={isLight}
                  onActivate={() => setActiveTile('workflow')}
                  baseTransform="rotateX(16deg) rotateY(-12deg) rotateZ(12deg)"
                  hoverTransform="rotateZ(4deg)"
                  className={`bottom-3 right-8 z-10 h-44 w-48 sm:bottom-2 sm:right-14 sm:h-48 sm:w-52 border ${
                    isLight
                      ? 'border-cyan-200/90 bg-gradient-to-br from-white/95 via-sky-50/90 to-indigo-100/85 shadow-[inset_1.5px_1.5px_0_rgba(255,255,255,0.95),inset_-2px_-2px_12px_rgba(14,165,233,0.14),0_24px_44px_-16px_rgba(14,165,233,0.22)]'
                      : 'border-cyan-200/30 bg-gradient-to-br from-indigo-500/25 via-[#13183b]/80 to-[#0a0d22]/90 shadow-[inset_1px_1px_0_rgba(255,255,255,0.35),inset_-2px_-2px_12px_rgba(56,189,248,0.2),0_28px_50px_-15px_rgba(0,0,0,0.88),0_0_40px_-12px_rgba(56,189,248,0.3)]'
                  }`}
                >
                  {/* Glowing Zig-Zag Arrow Path matching reference */}
                  <svg
                    viewBox="0 0 140 110"
                    className={`h-28 w-28 transition-transform duration-300 group-hover:scale-110 ${
                      isLight
                        ? 'drop-shadow-[0_8px_14px_rgba(14,165,233,0.22)]'
                        : 'drop-shadow-[0_0_14px_rgba(165,243,252,0.65)]'
                    }`}
                    fill="none"
                  >
                    <path
                      d="M22 44 L44 30 L58 46 L86 24 L76 62 L98 60 L92 86"
                      stroke="url(#pathGlow)"
                      strokeWidth="5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                    <path
                      d="M28 32 L18 46 L34 50"
                      stroke={isLight ? '#4f46e5' : '#e0e7ff'}
                      strokeWidth="4.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                    <path
                      d="M80 78 L92 90 L102 74"
                      stroke={isLight ? '#0284c7' : '#a5f3fc'}
                      strokeWidth="4.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                    <defs>
                      <linearGradient id="pathGlow" x1="20" y1="24" x2="100" y2="86" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stopColor={isLight ? '#4f46e5' : '#e0e7ff'} />
                        <stop offset="50%" stopColor={isLight ? '#6366f1' : '#a5b4fc'} />
                        <stop offset="100%" stopColor={isLight ? '#0284c7' : '#67e8f9'} />
                      </linearGradient>
                    </defs>
                  </svg>
                </Glass3DTile>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
