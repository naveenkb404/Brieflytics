import React from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Users,
  Sparkles,
  GitMerge,
  ShieldCheck,
  Target,
  Eye,
  ArrowRight,
  Briefcase,
  Code2,
  Compass,
} from 'lucide-react';
import { GlassCard, PageHeader, Button, StatusBadge, Badge } from '../components/ui';

const TARGET_USERS = [
  {
    role: 'Digital Agencies & Studios',
    description:
      'Align stakeholders on exact scope before signing fixed-bid SOWs or kicking off design sprints.',
    icon: Briefcase,
  },
  {
    role: 'Product & Project Managers',
    description:
      'Convert sprawling Slack threads and email chains into structured PRDs and prioritized open questions.',
    icon: Compass,
  },
  {
    role: 'Engineering & Tech Leads',
    description:
      'Spot missing auth, compliance, and integration constraints early instead of mid-sprint.',
    icon: Code2,
  },
];

const PRINCIPLES = [
  {
    title: 'Evidence Over Assumption',
    description:
      'Every requirement in BriefReady is anchored to an explicit client quote or flagged as missing—never hallucinated.',
    icon: Eye,
  },
  {
    title: 'Clarity Before Commitment',
    description:
      'Teams should never commit to timelines or budgets while critical decisions remain unconfirmed.',
    icon: Target,
  },
  {
    title: 'Human-in-the-Loop Control',
    description:
      'Deliverables checklists and client question lists are fully editable so your team stays in command.',
    icon: ShieldCheck,
  },
];

export function AboutPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-16 px-4 py-12 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="About Brieflytics"
        title="Why we built BriefReady"
        description="Projects rarely fail in execution—they fail in ambiguity. Brieflytics exists to give teams clarity before commitment."
        actions={
          <Link to="/workspace">
            <Button variant="primary" rightIcon={ArrowRight} className="group">
              Open Workspace
            </Button>
          </Link>
        }
      />

      {/* Problem & Solution */}
      <section className="grid gap-6 md:grid-cols-2">
        <GlassCard className="space-y-4 border-rose-500/20">
          <div className="flex items-center gap-2.5 text-rose-300">
            <AlertCircle className="h-5 w-5" />
            <h2 className="text-lg font-semibold text-white">The Problem</h2>
          </div>
          <p className="text-sm leading-relaxed text-slate-300">
            Client project requests arrive fragmented across emails, chat messages, and call notes.
            Important constraints—like compliance rules, auth providers, or launch cutoffs—are
            either buried in paragraphs or completely omitted.
          </p>
          <p className="text-sm leading-relaxed text-slate-400">
            When teams estimate or start building on top of vague requests, the result is scope
            creep, rework, and misaligned expectations.
          </p>
        </GlassCard>

        <GlassCard className="space-y-4 border-cyan-400/20">
          <div className="flex items-center gap-2.5 text-cyan-300">
            <Sparkles className="h-5 w-5" />
            <h2 className="text-lg font-semibold text-white">The Solution</h2>
          </div>
          <p className="text-sm leading-relaxed text-slate-300">
            <strong className="text-white">BriefReady</strong> transforms raw, unstructured
            client requests into structured, evidence-backed project briefs in seconds.
          </p>
          <div className="flex flex-wrap gap-2 pt-1">
            <StatusBadge status="confirmed" />
            <StatusBadge status="unclear" />
            <StatusBadge status="missing" />
          </div>
          <p className="text-sm leading-relaxed text-slate-400">
            It separates what is explicitly agreed from what needs clarification, generates an
            editable deliverables checklist, and drafts prioritized questions to send back to the
            client.
          </p>
        </GlassCard>
      </section>

      {/* Target Users */}
      <section className="space-y-6">
        <div className="flex items-center gap-2.5">
          <Users className="h-5 w-5 text-cyan-400" />
          <h2 className="text-xl font-bold text-white sm:text-2xl">Who BriefReady Is For</h2>
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {TARGET_USERS.map((user) => {
            const Icon = user.icon;
            return (
              <GlassCard key={user.role} interactive className="space-y-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10 text-cyan-300">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-white">{user.role}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{user.description}</p>
              </GlassCard>
            );
          })}
        </div>
      </section>

      {/* Workflow Overview */}
      <section className="space-y-6">
        <div className="flex items-center gap-2.5">
          <GitMerge className="h-5 w-5 text-indigo-400" />
          <h2 className="text-xl font-bold text-white sm:text-2xl">The BriefReady Workflow</h2>
        </div>
        <GlassCard className="grid gap-6 md:grid-cols-3">
          <div className="space-y-2 border-b border-white/[0.06] pb-4 md:border-b-0 md:border-r md:pb-0 md:pr-6">
            <Badge variant="cyan">1. Ingest</Badge>
            <h3 className="text-base font-semibold text-white">Paste Unstructured Text</h3>
            <p className="text-sm text-slate-400">
              Bring in raw emails, Slack threads, or meeting transcripts without manual cleanup.
            </p>
          </div>
          <div className="space-y-2 border-b border-white/[0.06] pb-4 md:border-b-0 md:border-r md:pb-0 md:pr-6">
            <Badge variant="indigo">2. Triage</Badge>
            <h3 className="text-base font-semibold text-white">Classify With Evidence</h3>
            <p className="text-sm text-slate-400">
              Review Confirmed, Unclear, and Missing requirements side-by-side with exact quotes.
            </p>
          </div>
          <div className="space-y-2">
            <Badge variant="emerald">3. Align</Badge>
            <h3 className="text-base font-semibold text-white">Finalize Brief &amp; Questions</h3>
            <p className="text-sm text-slate-400">
              Refine the deliverables checklist and send prioritized questions before kickoff.
            </p>
          </div>
        </GlassCard>
      </section>

      {/* Product Principles */}
      <section className="space-y-6 pb-6">
        <h2 className="text-xl font-bold text-white sm:text-2xl">Product Principles</h2>
        <div className="grid gap-6 md:grid-cols-3">
          {PRINCIPLES.map((principle) => {
            const Icon = principle.icon;
            return (
              <GlassCard key={principle.title} interactive className="space-y-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-400/20 bg-indigo-500/10 text-indigo-300">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-white">{principle.title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{principle.description}</p>
              </GlassCard>
            );
          })}
        </div>
      </section>
    </div>
  );
}
