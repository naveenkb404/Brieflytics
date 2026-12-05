import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  SearchCheck,
  ClipboardCheck,
  ShieldCheck,
  Layers,
  ListChecks,
  ArrowRight,
  MessageSquareQuote,
  CheckSquare,
  Square,
} from 'lucide-react';
import { GlassCard, Button, StatusBadge, Badge } from '../components/ui';
import { HeroSection } from '../components/landing/HeroSection';
import { SAMPLE_REQUEST_TEXT, SAMPLE_ANALYSIS } from '../data/mockBriefs';

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Paste Your Request',
    description:
      'Drop in raw client emails, Slack threads, or discovery call notes—no formatting required.',
    icon: FileText,
  },
  {
    step: '02',
    title: "Identify What's Missing",
    description:
      'BriefReady separates Confirmed scope from Unclear assumptions and Missing decisions with direct quote evidence.',
    icon: SearchCheck,
  },
  {
    step: '03',
    title: 'Build Your Project Brief',
    description:
      'Review an editable deliverables checklist and send prioritized clarification questions before committing.',
    icon: ClipboardCheck,
  },
];

const FEATURE_CARDS = [
  {
    title: 'Evidence-Linked Analysis',
    description:
      'Every extracted requirement links directly back to the exact sentence in the client message so nothing is guessed or lost in translation.',
    icon: ShieldCheck,
    badge: 'Traceable',
  },
  {
    title: 'Intelligent Requirement Classification',
    description:
      'Automatically triage scope into Confirmed, Unclear, and Missing buckets so teams spot ambiguity before estimates are locked.',
    icon: Layers,
    badge: 'Triage Engine',
  },
  {
    title: 'Actionable Project Planning',
    description:
      'Generate editable deliverables checklists and prioritized client follow-up questions ready to copy into your kickoff.',
    icon: ListChecks,
    badge: 'Kickoff Ready',
  },
];

export function LandingPage() {
  const [activeFilter, setActiveFilter] = useState('all');
  const [deliverables, setDeliverables] = useState(SAMPLE_ANALYSIS.deliverables);

  const filteredRequirements =
    activeFilter === 'all'
      ? SAMPLE_ANALYSIS.requirements
      : SAMPLE_ANALYSIS.requirements.filter((req) => req.status === activeFilter);

  const toggleDeliverable = (id) => {
    setDeliverables((prev) =>
      prev.map((item) => (item.id === id ? { ...item, done: !item.done } : item))
    );
  };

  return (
    <div>
      {/* Exact Interactive Hero Section */}
      <HeroSection />

      {/* Product Preview Section */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mb-10 flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
          <div className="space-y-2">
            <Badge variant="cyan">Interactive Product Preview</Badge>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              From unstructured thread to structured brief
            </h2>
            <p className="max-w-2xl text-sm text-slate-400 sm:text-base">
              Explore a live sample of how BriefReady turns a messy client email into clear
              requirements, evidence quotes, and deliverables.
            </p>
          </div>
          <Link to="/workspace">
            <Button variant="secondary" size="sm" rightIcon={ArrowRight} className="group">
              Try with your own text
            </Button>
          </Link>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left: Sample Unstructured Request */}
          <GlassCard className="lg:col-span-5 flex flex-col justify-between space-y-5">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Raw Client Request
                </span>
                <Badge variant="neutral">{SAMPLE_ANALYSIS.channel}</Badge>
              </div>
              <div className="rounded-xl border border-white/[0.06] bg-[#060914]/70 p-4 text-sm leading-relaxed text-slate-300">
                <MessageSquareQuote className="mb-2 h-4 w-4 text-cyan-400" />
                {SAMPLE_REQUEST_TEXT}
              </div>
            </div>

            {/* Interactive Deliverables Preview */}
            <div className="space-y-2.5 border-t border-white/[0.06] pt-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Editable Deliverables
                </span>
                <span className="text-xs text-slate-400">
                  {deliverables.filter((d) => d.done).length}/{deliverables.length} checked
                </span>
              </div>
              <div className="space-y-2">
                {deliverables.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => toggleDeliverable(item.id)}
                    className="flex w-full items-center gap-2.5 rounded-lg border border-white/[0.05] bg-white/[0.02] px-3 py-2 text-left text-xs text-slate-200 transition-colors hover:border-cyan-400/30 hover:bg-white/[0.05] cursor-pointer"
                  >
                    {item.done ? (
                      <CheckSquare className="h-4 w-4 shrink-0 text-emerald-400" />
                    ) : (
                      <Square className="h-4 w-4 shrink-0 text-slate-500" />
                    )}
                    <span className={item.done ? 'text-slate-300' : 'text-slate-400'}>
                      {item.label}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </GlassCard>

          {/* Right: Structured Analysis */}
          <GlassCard className="lg:col-span-7 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] pb-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                  BriefReady Analysis
                </p>
                <h3 className="text-lg font-semibold text-white">{SAMPLE_ANALYSIS.title}</h3>
              </div>

              {/* Filterable Status Pills */}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setActiveFilter('all')}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer ${
                    activeFilter === 'all'
                      ? 'border-cyan-400/50 bg-cyan-400/15 text-cyan-200'
                      : 'border-white/10 bg-white/[0.03] text-slate-400 hover:text-white'
                  }`}
                >
                  All ({SAMPLE_ANALYSIS.requirements.length})
                </button>
                <button
                  type="button"
                  onClick={() => setActiveFilter('confirmed')}
                  className="cursor-pointer"
                >
                  <StatusBadge
                    status="confirmed"
                    count={
                      SAMPLE_ANALYSIS.requirements.filter((r) => r.status === 'confirmed').length
                    }
                    className={activeFilter === 'confirmed' ? 'ring-2 ring-emerald-400/40' : ''}
                  />
                </button>
                <button
                  type="button"
                  onClick={() => setActiveFilter('unclear')}
                  className="cursor-pointer"
                >
                  <StatusBadge
                    status="unclear"
                    count={SAMPLE_ANALYSIS.requirements.filter((r) => r.status === 'unclear').length}
                    className={activeFilter === 'unclear' ? 'ring-2 ring-amber-400/40' : ''}
                  />
                </button>
                <button
                  type="button"
                  onClick={() => setActiveFilter('missing')}
                  className="cursor-pointer"
                >
                  <StatusBadge
                    status="missing"
                    count={SAMPLE_ANALYSIS.requirements.filter((r) => r.status === 'missing').length}
                    className={activeFilter === 'missing' ? 'ring-2 ring-rose-400/40' : ''}
                  />
                </button>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              {filteredRequirements.map((req) => (
                <div
                  key={req.id}
                  className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-3.5 transition-all duration-200 hover:border-white/15 hover:bg-white/[0.05]"
                >
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <StatusBadge status={req.status} />
                    <span className="text-[11px] text-slate-500">{req.category}</span>
                  </div>
                  <p className="text-sm font-medium text-white">{req.title}</p>
                  <p className="mt-1.5 text-xs italic text-slate-400">{req.evidence}</p>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      </section>

      {/* Three-Step Workflow Section */}
      <section
        id="workflow"
        className="border-y border-white/[0.06] bg-[#080d1c]/60 py-20"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mb-12 max-w-2xl space-y-2">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-400">
              How It Works
            </p>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Three steps to alignment before you build
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            {WORKFLOW_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <GlassCard key={item.step} interactive className="flex flex-col justify-between">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10 text-cyan-300">
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="text-xs font-bold tracking-widest text-slate-500">
                        STEP {item.step}
                      </span>
                    </div>
                    <h3 className="text-lg font-semibold text-white">{item.title}</h3>
                    <p className="text-sm leading-relaxed text-slate-400">{item.description}</p>
                  </div>
                </GlassCard>
              );
            })}
          </div>
        </div>
      </section>

      {/* Feature Cards Section */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mb-12 max-w-2xl space-y-2">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-indigo-400">
            Core Capabilities
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Built for precision, not guesswork
          </h2>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          {FEATURE_CARDS.map((feature) => {
            const Icon = feature.icon;
            return (
              <GlassCard key={feature.title} interactive className="space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-indigo-400/25 bg-indigo-500/10 text-indigo-300">
                    <Icon className="h-5 w-5" />
                  </div>
                  <Badge variant="indigo">{feature.badge}</Badge>
                </div>
                <h3 className="text-lg font-semibold text-white">{feature.title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{feature.description}</p>
              </GlassCard>
            );
          })}
        </div>
      </section>

      {/* Final CTA Section */}
      <section className="mx-auto max-w-7xl px-4 pb-24 sm:px-6 lg:px-8">
        <GlassCard
          padding="lg"
          className="relative overflow-hidden border-cyan-400/20 bg-gradient-to-br from-[#0e1733]/90 via-[#0b1228]/90 to-[#0d1936]/90 text-center"
        >
          <div className="mx-auto max-w-2xl space-y-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-400">
              Clarity Before Commitment
            </p>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-4xl">
              Stop guessing what the client meant.
            </h2>
            <p className="text-sm leading-relaxed text-slate-300 sm:text-base">
              Start structuring your client requests into evidence-backed briefs with clear
              deliverables and prioritized questions.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
              <Link to="/workspace">
                <Button variant="primary" size="lg" rightIcon={ArrowRight} className="group">
                  Start Building Your Brief
                </Button>
              </Link>
              <Link to="/about">
                <Button variant="secondary" size="lg">
                  Learn More About Brieflytics
                </Button>
              </Link>
            </div>
          </div>
        </GlassCard>
      </section>
    </div>
  );
}
