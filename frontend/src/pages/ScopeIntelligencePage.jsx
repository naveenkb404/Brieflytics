import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Flame,
  Info,
  AlertTriangle,
  XCircle,
  ArrowRight,
  Compass,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  Badge,
  StatusBadge,
  Button,
} from '../components/ui';
import { useBrief } from '../context/BriefContext';

const HEATMAP_CATEGORIES = [
  {
    name: 'Timeline & Deadlines',
    level: 'High',
    score: 88,
    reason: 'Urgent wording ("as quickly as possible") without a calendar cutoff.',
    intensity: 'bg-rose-500/20 border-rose-500/40 text-rose-200',
  },
  {
    name: 'Commercials & Budget',
    level: 'High',
    score: 85,
    reason: 'No budget range or pricing ceiling specified in the request.',
    intensity: 'bg-rose-500/20 border-rose-500/40 text-rose-200',
  },
  {
    name: 'Content Ownership',
    level: 'High',
    score: 76,
    reason: 'Client needs "help with website content" — copywriting scope undefined.',
    intensity: 'bg-amber-500/20 border-amber-500/40 text-amber-200',
  },
  {
    name: 'Governance & Revisions',
    level: 'Medium',
    score: 65,
    reason: 'Revision rounds and final approval criteria are missing.',
    intensity: 'bg-amber-500/15 border-amber-500/35 text-amber-200',
  },
  {
    name: 'Design Direction',
    level: 'Medium',
    score: 54,
    reason: '"Modern website" is subjective without visual references.',
    intensity: 'bg-amber-500/15 border-amber-500/30 text-amber-200',
  },
  {
    name: 'Core Pages & Mobile',
    level: 'Low',
    score: 18,
    reason: 'Homepage, membership plans, trainer profiles, contact, and mobile confirmed.',
    intensity: 'bg-emerald-500/15 border-emerald-500/30 text-emerald-200',
  },
];

export function ScopeIntelligencePage() {
  const { analysis } = useBrief();

  const metrics = useMemo(() => {
    const reqs = analysis.requirements || [];
    const missing = reqs.filter((r) => r.status === 'missing');
    const unclear = reqs.filter((r) => r.status === 'unclear');
    const confirmed = reqs.filter((r) => r.status === 'confirmed');

    // Transparent, explainable demo formula:
    // +10 per missing item (max 50), +8 per unclear item (max 32), +18 baseline if no budget/timeline
    const missingPoints = Math.min(missing.length * 10, 50);
    const unclearPoints = Math.min(unclear.length * 8, 32);
    const rawScore = Math.min(missingPoints + unclearPoints, 100);

    const tier =
      rawScore >= 65
        ? { label: 'High Risk', variant: 'rose' }
        : rawScore >= 35
        ? { label: 'Moderate Risk', variant: 'amber' }
        : { label: 'Low Risk', variant: 'emerald' };

    return {
      missing,
      unclear,
      confirmed,
      missingPoints,
      unclearPoints,
      rawScore,
      tier,
    };
  }, [analysis.requirements]);

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Scope Intelligence"
        title="Scope Risk & Ambiguity Heatmap"
        description="Transparent risk indicators highlighting where subjective language or missing client decisions could cause rework."
        actions={
          <Link to="/questions">
            <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
              Resolve via Client Questions
            </Button>
          </Link>
        }
      />

      {/* Demo Estimate Transparency Banner */}
      <GlassCard padding="sm" className="flex items-start gap-3 border-cyan-400/25 bg-cyan-500/[0.05]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-cyan-300" />
        <p className="text-xs leading-relaxed text-slate-300">
          <strong className="text-white">Explainable Demo Estimate:</strong> This risk score is a deterministic frontend demonstration calculated from your current Missing ({metrics.missing.length} × 10 pts) and Unclear ({metrics.unclear.length} × 8 pts) counts. It is not a validated predictive model.
        </p>
      </GlassCard>

      {/* Overall Scope Risk + Transparent Formula */}
      <div className="grid gap-6 lg:grid-cols-12">
        <GlassCard className="lg:col-span-5 flex flex-col justify-between space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-white">
              <Flame className="h-5 w-5 text-amber-400" />
              <h2 className="text-base font-semibold">Overall Scope-Risk Indicator</h2>
            </div>
            <Badge variant={metrics.tier.variant}>{metrics.tier.label}</Badge>
          </div>

          <div className="space-y-2">
            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-bold text-white">{metrics.rawScore}</span>
              <span className="text-sm text-slate-400">/ 100 (Demo Estimate)</span>
            </div>
            <div className="h-3 w-full overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-amber-400 to-rose-500 transition-all duration-500"
                style={{ width: `${metrics.rawScore}%` }}
              />
            </div>
          </div>

          {/* Transparent Formula Breakdown */}
          <div className="space-y-2 rounded-xl border border-white/[0.06] bg-[#060914]/65 p-3.5 text-xs">
            <p className="font-semibold uppercase tracking-wider text-slate-400">
              How This Score Is Calculated
            </p>
            <div className="flex justify-between text-slate-300">
              <span>Missing Decisions ({metrics.missing.length} × 10 pts)</span>
              <span className="font-semibold text-rose-300">+{metrics.missingPoints} pts</span>
            </div>
            <div className="flex justify-between text-slate-300">
              <span>Unclear Phrases ({metrics.unclear.length} × 8 pts)</span>
              <span className="font-semibold text-amber-300">+{metrics.unclearPoints} pts</span>
            </div>
            <div className="flex justify-between border-t border-white/[0.06] pt-2 font-semibold text-white">
              <span>Total Demo Risk Score</span>
              <span>{metrics.rawScore} pts</span>
            </div>
          </div>
        </GlassCard>

        {/* Risk Category Heatmap */}
        <GlassCard className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Category Ambiguity Heatmap</h2>
            <span className="text-xs text-slate-400">6 scope dimensions</span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {HEATMAP_CATEGORIES.map((cat) => (
              <div
                key={cat.name}
                className={`rounded-xl border p-3.5 transition-transform duration-200 hover:-translate-y-0.5 ${cat.intensity}`}
              >
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{cat.name}</span>
                  <span className="rounded-full bg-black/30 px-2 py-0.5 text-[11px] font-bold">
                    {cat.level} ({cat.score}%)
                  </span>
                </div>
                <p className="text-xs opacity-90 leading-relaxed">{cat.reason}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Ambiguous Phrase Detection & Missing Information Analysis */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-amber-300">
              <AlertTriangle className="h-4 w-4" />
              <h2 className="text-base font-semibold text-white">Ambiguous Phrase Detection</h2>
            </div>
            <StatusBadge status="unclear" count={metrics.unclear.length} />
          </div>

          <div className="space-y-3">
            {metrics.unclear.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/[0.06] bg-white/[0.025] p-3.5 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">{item.title}</span>
                  <Badge variant="amber">Medium-High Priority</Badge>
                </div>
                {item.sourcePhrase && (
                  <p className="text-xs italic text-cyan-200/80">
                    Source: &ldquo;{item.sourcePhrase}&rdquo;
                  </p>
                )}
                <p className="text-xs text-slate-400">{item.explanation}</p>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-rose-300">
              <XCircle className="h-4 w-4" />
              <h2 className="text-base font-semibold text-white">Missing Information Analysis</h2>
            </div>
            <StatusBadge status="missing" count={metrics.missing.length} />
          </div>

          <div className="space-y-3">
            {metrics.missing.map((item, idx) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/[0.06] bg-white/[0.025] p-3.5 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">{item.title}</span>
                  <Badge variant={idx < 2 ? 'rose' : 'amber'}>
                    {idx < 2 ? 'High Priority' : 'Medium Priority'}
                  </Badge>
                </div>
                <p className="text-xs text-slate-400">{item.explanation}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Recommended Clarification Actions */}
      <GlassCard className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-cyan-300">
            <Compass className="h-4 w-4" />
            <h2 className="text-sm font-semibold text-white">Recommended Clarification Actions</h2>
          </div>
          <p className="text-xs text-slate-400">
            Send the 3 High-Priority questions (deadline, budget, content ownership) via the Client Questions or Alignment Portal before locking estimates.
          </p>
        </div>
        <div className="flex shrink-0 gap-3">
          <Link to="/alignment">
            <Button variant="secondary" size="sm">
              Open Alignment Portal
            </Button>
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
