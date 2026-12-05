import React from 'react';
import { NavLink } from 'react-router-dom';
import { FileEdit, SearchCheck, FileCheck2, HelpCircle, ChevronRight } from 'lucide-react';

const STEPS = [
  { label: '1. Request', to: '/workspace', icon: FileEdit },
  { label: '2. Analysis', to: '/analysis', icon: SearchCheck },
  { label: '3. Project Brief', to: '/brief', icon: FileCheck2 },
  { label: '4. Client Questions', to: '/questions', icon: HelpCircle },
];

export function WorkflowStepper() {
  return (
    <nav
      aria-label="BriefReady workflow"
      className="no-print flex flex-wrap items-center gap-2 rounded-2xl border border-white/[0.08] bg-[#0a1022]/75 p-2 backdrop-blur-xl"
    >
      {STEPS.map((step, index) => {
        const Icon = step.icon;
        return (
          <React.Fragment key={step.to}>
            <NavLink
              to={step.to}
              className={({ isActive }) =>
                `inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-medium transition-all duration-200 sm:text-sm ${
                  isActive
                    ? 'bg-gradient-to-r from-cyan-400/20 to-indigo-500/20 text-cyan-200 border border-cyan-400/35 shadow-sm'
                    : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100 border border-transparent'
                }`
              }
            >
              <Icon className="h-3.5 w-3.5 shrink-0" />
              <span>{step.label}</span>
            </NavLink>
            {index < STEPS.length - 1 && (
              <ChevronRight className="hidden h-4 w-4 text-slate-600 sm:inline-block" />
            )}
          </React.Fragment>
        );
      })}
    </nav>
  );
}
