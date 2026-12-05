import React from 'react';
import { Link } from 'react-router-dom';
import { Logo } from '../ui';

export function Footer() {
  return (
    <footer className="border-t border-white/[0.06] bg-[#050812]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-8 md:flex-row md:items-center">
          <div className="space-y-3 max-w-sm">
            <Logo showTagline />
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-cyan-400/90">
              Clarity Before Commitment.
            </p>
            <p className="text-sm leading-relaxed text-slate-400">
              Turn unclear client requests into structured, evidence-backed project briefs before
              your team writes a single line of code.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 text-sm">
            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Product
              </p>
              <ul className="space-y-2 text-slate-400">
                <li>
                  <Link to="/" className="transition-colors hover:text-white">
                    Home
                  </Link>
                </li>
                <li>
                  <Link to="/workspace" className="transition-colors hover:text-white">
                    Brief Builder
                  </Link>
                </li>
                <li>
                  <Link to="/workspace/analytics" className="transition-colors hover:text-white">
                    Analytics
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Company
              </p>
              <ul className="space-y-2 text-slate-400">
                <li>
                  <Link to="/about" className="transition-colors hover:text-white">
                    About Brieflytics
                  </Link>
                </li>
                <li>
                  <Link to="/signin" className="transition-colors hover:text-white">
                    Sign In
                  </Link>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-4 border-t border-white/[0.06] pt-6 text-xs text-slate-500 sm:flex-row">
          <p>© {new Date().getFullYear()} Brieflytics • BriefReady Platform. All rights reserved.</p>
          <p>Frontend Foundation • Built for Agency &amp; Product Teams</p>
        </div>
      </div>
    </footer>
  );
}
