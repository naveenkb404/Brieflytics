import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Flame, Info, ArrowRight, Compass, Loader2 } from 'lucide-react';
import { PageHeader, GlassCard, Badge, Button } from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { apiFetch } from '../lib/api';

const LEVEL_STYLES = {
  HIGH: 'bg-rose-500/20 border-rose-500/40 text-rose-200',
  MODERATE: 'bg-amber-500/15 border-amber-500/35 text-amber-200',
  LOW: 'bg-emerald-500/15 border-emerald-500/30 text-emerald-200',
};

export function ScopeIntelligencePage() {
  const { activeProject } = useBrief();
  const [intel, setIntel] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeProject?.id) return;
    let active = true;
    setLoading(true);
    apiFetch(`/api/v1/projects/${activeProject.id}/scope-intelligence`)
      .then((res) => {
        if (active) setIntel(res);
      })
      .catch(() => {
        if (active) setIntel(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeProject?.id]);

  if (!activeProject?.id) {
    return (
      <GlassCard className="space-y-4 py-10 text-center">
        <h2 className="text-lg font-semibold text-white">No Active Project Selected</h2>
        <p className="text-sm text-slate-400">
          Analyze a project request or open a saved project to view Scope Intelligence.
        </p>
        <Link to="/workspace" className="inline-block">
          <Button variant="primary">Create New Brief</Button>
        </Link>
      </GlassCard>
    );
  }

  if (loading || !intel) {
    return (
      <GlassCard className="flex items-center gap-3 text-sm text-slate-300">
        <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
        <span>Calculating scope risk &amp; ambiguity heatmap...</span>
      </GlassCard>
    );
  }

  const tierVariant =
    intel.risk_level === 'HIGH' ? 'rose' : intel.risk_level === 'MODERATE' ? 'amber' : 'emerald';

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={activeProject.project_name}
        title="Scope Risk & Ambiguity Heatmap"
        description="Transparent rule-based risk indicators computed from your PostgreSQL requirements and open questions."
        actions={
          <Link to="/questions">
            <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
              Resolve via Client Questions
            </Button>
          </Link>
        }
      />

      <GlassCard padding="sm" className="flex items-start gap-3 border-cyan-400/25 bg-cyan-500/[0.05]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-cyan-300" />
        <p className="text-xs leading-relaxed text-slate-300">
          <strong className="text-white">Explainable Estimate:</strong> {intel.disclaimer}
        </p>
      </GlassCard>

      <div className="grid gap-6 lg:grid-cols-12">
        <GlassCard className="lg:col-span-5 flex flex-col justify-between space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-white">
              <Flame className="h-5 w-5 text-amber-400" />
              <h2 className="text-base font-semibold">Overall Scope-Risk Indicator</h2>
            </div>
            <Badge variant={tierVariant}>{intel.risk_level} RISK</Badge>
          </div>

          <div className="space-y-2">
            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-bold text-white">{intel.overall_risk_score}</span>
              <span className="text-sm text-slate-400">/ 100 (Estimate)</span>
            </div>
            <div className="h-3 w-full overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-amber-400 to-rose-500 transition-all duration-500"
                style={{ width: `${intel.overall_risk_score}%` }}
              />
            </div>
          </div>

          <div className="space-y-2 rounded-xl border border-white/[0.06] bg-[#060914]/65 p-3.5 text-xs">
            <p className="font-semibold uppercase tracking-wider text-slate-400">
              Score Breakdown
            </p>
            {Object.entries(intel.score_breakdown || {}).map(([key, val]) => (
              <div key={key} className="flex justify-between text-slate-300">
                <span className="capitalize">{key.replace(/_/g, ' ')}</span>
                <span className="font-semibold text-cyan-300">+{val} pts</span>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Category Ambiguity Heatmap</h2>
            <span className="text-xs text-slate-400">{intel.risk_categories.length} dimensions</span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {intel.risk_categories.map((cat) => (
              <div
                key={cat.category}
                className={`rounded-xl border p-3.5 transition-transform duration-200 hover:-translate-y-0.5 ${
                  LEVEL_STYLES[cat.level] || LEVEL_STYLES.MODERATE
                }`}
              >
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{cat.category}</span>
                  <span className="rounded-full bg-black/30 px-2 py-0.5 text-[11px] font-bold">
                    {cat.level} ({cat.score}%)
                  </span>
                </div>
                <p className="text-xs leading-relaxed opacity-90">{cat.explanation}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      <GlassCard className="space-y-4">
        <h2 className="text-base font-semibold text-white">Identified Issues</h2>
        {intel.identified_issues.length === 0 ? (
          <p className="text-xs text-slate-400">No unresolved issues detected.</p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {intel.identified_issues.map((issue, idx) => (
              <div key={idx} className="rounded-xl border border-white/[0.06] bg-white/[0.025] p-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">{issue.title}</span>
                  <Badge variant={issue.priority === 'HIGH' ? 'rose' : 'amber'}>{issue.priority}</Badge>
                </div>
                <p className="text-xs text-slate-400">{issue.explanation}</p>
              </div>
            ))}
          </div>
        )}
      </GlassCard>

      <GlassCard className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 text-cyan-300">
            <Compass className="h-4 w-4" />
            <h2 className="text-sm font-semibold text-white">Recommended Clarification Actions</h2>
          </div>
          <ul className="list-disc pl-5 text-xs text-slate-400 space-y-1">
            {intel.recommended_actions.map((act) => (
              <li key={act}>{act}</li>
            ))}
          </ul>
        </div>
        <div className="flex shrink-0 gap-3">
          <Link to="/alignment">
            <Button variant="secondary" size="sm">Open Alignment Portal</Button>
          </Link>
          <Link to="/questions">
            <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
              View Questions
            </Button>
          </Link>
        </div>
      </GlassCard>
    </div>
  );
}
