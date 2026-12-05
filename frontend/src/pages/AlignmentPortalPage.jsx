import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  Code2,
  Send,
  Loader2,
  History,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ArrowRight,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  Badge,
  StatusBadge,
  Textarea,
  Button,
} from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

const AGREEMENT_STATUSES = [
  { label: 'Awaiting Clarification', variant: 'amber' },
  { label: 'Ready for Review', variant: 'cyan' },
  { label: 'Changes Requested', variant: 'rose' },
  { label: 'Agreed', variant: 'emerald' },
];

const INITIAL_VERSIONS = [
  {
    version: 'v1.0',
    timestamp: 'Initial Extraction',
    author: 'BriefReady Engine',
    status: 'Awaiting Clarification',
    summary: '7 confirmed requirements extracted; 3 unclear phrases and 5 missing decisions flagged.',
  },
];

export function AlignmentPortalPage() {
  const { analysis, briefDoc, questions } = useBrief();
  const { showToast } = useToast();

  const [viewMode, setViewMode] = useState('client'); // 'client' | 'developer'
  const [agreementStatus, setAgreementStatus] = useState(() => {
    try {
      return localStorage.getItem('briefready_alignment_status') || 'Awaiting Clarification';
    } catch {
      return 'Awaiting Clarification';
    }
  });
  const [responses, setResponses] = useState(() => {
    try {
      const saved = localStorage.getItem('briefready_client_responses');
      return saved ? JSON.parse(saved) : {};
    } catch {
      return {};
    }
  });
  const [versions, setVersions] = useState(() => {
    try {
      const saved = localStorage.getItem('briefready_alignment_versions');
      return saved ? JSON.parse(saved) : INITIAL_VERSIONS;
    } catch {
      return INITIAL_VERSIONS;
    }
  });
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    try {
      localStorage.setItem('briefready_alignment_status', agreementStatus);
    } catch {
      // ignore
    }
  }, [agreementStatus]);

  useEffect(() => {
    try {
      localStorage.setItem('briefready_client_responses', JSON.stringify(responses));
    } catch {
      // ignore
    }
  }, [responses]);

  useEffect(() => {
    try {
      localStorage.setItem('briefready_alignment_versions', JSON.stringify(versions));
    } catch {
      // ignore
    }
  }, [versions]);

  const confirmedReqs = (analysis.requirements || []).filter((r) => r.status === 'confirmed');
  const unclearReqs = (analysis.requirements || []).filter((r) => r.status === 'unclear');
  const missingReqs = (analysis.requirements || []).filter((r) => r.status === 'missing');
  const answeredCount = Object.values(responses).filter((v) => v && v.trim().length > 0).length;

  const currentStatusMeta =
    AGREEMENT_STATUSES.find((s) => s.label === agreementStatus) || AGREEMENT_STATUSES[0];

  const handleSubmitClarification = (e) => {
    e.preventDefault();
    if (answeredCount === 0) {
      showToast('Please enter at least one clarification response before submitting.', 'warning');
      return;
    }
    setSubmitting(true);
    setTimeout(() => {
      const nextStatus = 'Ready for Review';
      const nextVersionNum = `v1.${versions.length}`;
      const newEntry = {
        version: nextVersionNum,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        author: viewMode === 'client' ? 'Client Stakeholder (Demo)' : 'Developer Lead',
        status: nextStatus,
        summary: `Submitted ${answeredCount} clarification response(s) for scope review.`,
      };
      setAgreementStatus(nextStatus);
      setVersions((prev) => [newEntry, ...prev]);
      setSubmitting(false);
      showToast(`Clarifications submitted (${nextVersionNum}) — status set to Ready for Review.`, 'success');
    }, 800);
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Shared Alignment Portal"
        title="Client Alignment & Scope Review"
        description="Collaborate with stakeholders to resolve open questions and track versioned scope sign-off before development begins."
        actions={
          <div className="flex items-center rounded-xl border border-white/10 bg-white/[0.04] p-1">
            <button
              type="button"
              onClick={() => setViewMode('client')}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                viewMode === 'client'
                  ? 'bg-cyan-400/20 text-cyan-200 border border-cyan-400/35'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Users className="h-3.5 w-3.5" />
              <span>Demo Client View</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('developer')}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                viewMode === 'developer'
                  ? 'bg-indigo-500/25 text-indigo-200 border border-indigo-400/35'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Code2 className="h-3.5 w-3.5" />
              <span>Developer View</span>
            </button>
          </div>
        }
      />

      {/* Non-Binding Legal Notice */}
      <GlassCard padding="sm" className="flex flex-wrap items-center justify-between gap-3 border-amber-400/25 bg-amber-500/[0.05]">
        <div className="flex items-center gap-2.5 text-xs text-amber-200">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            <strong>Non-Binding Alignment Record:</strong> Status updates and scope confirmations in this portal are for project alignment only and do not constitute a legally binding contract.
          </span>
        </div>
        <Badge variant={currentStatusMeta.variant}>{agreementStatus}</Badge>
      </GlassCard>

      {/* Project Summary & Agreement Status */}
      <div className="grid gap-6 lg:grid-cols-12">
        <GlassCard className="lg:col-span-8 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                Active Project Brief
              </p>
              <h2 className="text-lg font-bold text-white">Fitness Studio Website</h2>
            </div>
            <Badge variant={currentStatusMeta.variant}>{agreementStatus}</Badge>
          </div>

          <p className="text-sm leading-relaxed text-slate-300">
            {briefDoc.projectOverview}
          </p>

          {/* Status Selector (Developer View or Demo Control) */}
          <div className="border-t border-white/[0.06] pt-4 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              {viewMode === 'developer'
                ? 'Developer Scope Review Status Control'
                : 'Current Alignment Status'}
            </p>
            <div className="flex flex-wrap gap-2">
              {AGREEMENT_STATUSES.map((st) => (
                <button
                  key={st.label}
                  type="button"
                  onClick={() => {
                    setAgreementStatus(st.label);
                    showToast(`Agreement status updated to "${st.label}".`, 'info');
                  }}
                  className={`cursor-pointer rounded-full border px-3 py-1 text-xs font-medium transition-all ${
                    agreementStatus === st.label
                      ? 'border-cyan-400/60 bg-cyan-400/20 text-white ring-2 ring-cyan-400/30'
                      : 'border-white/10 bg-white/[0.03] text-slate-400 hover:text-white'
                  }`}
                >
                  {st.label}
                </button>
              ))}
            </div>
          </div>
        </GlassCard>

        {/* Scope Review Summary */}
        <GlassCard className="lg:col-span-4 space-y-4">
          <h2 className="text-base font-semibold text-white">Scope Review Summary</h2>
          <div className="space-y-2.5 text-sm">
            <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] px-3 py-2">
              <span className="flex items-center gap-2 text-emerald-300">
                <CheckCircle2 className="h-4 w-4" /> Confirmed
              </span>
              <span className="font-semibold text-white">{confirmedReqs.length}</span>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] px-3 py-2">
              <span className="flex items-center gap-2 text-amber-300">
                <AlertTriangle className="h-4 w-4" /> Unclear
              </span>
              <span className="font-semibold text-white">{unclearReqs.length}</span>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] px-3 py-2">
              <span className="flex items-center gap-2 text-rose-300">
                <XCircle className="h-4 w-4" /> Missing
              </span>
              <span className="font-semibold text-white">{missingReqs.length}</span>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] px-3 py-2">
              <span className="text-slate-300">Client Responses</span>
              <span className="font-semibold text-cyan-300">
                {answeredCount}/{questions.length}
              </span>
            </div>
          </div>
          <Link to="/sow" className="block pt-1">
            <Button variant="secondary" size="sm" rightIcon={ArrowRight} className="w-full group">
              Proceed to SoW Draft
            </Button>
          </Link>
        </GlassCard>
      </div>

      {/* Confirmed / Unclear / Missing Breakdown */}
      <div className="grid gap-5 md:grid-cols-3">
        <GlassCard className="space-y-3">
          <StatusBadge status="confirmed" count={confirmedReqs.length} />
          <ul className="space-y-2 text-xs text-slate-300">
            {confirmedReqs.map((r) => (
              <li key={r.id} className="rounded-lg border border-white/[0.05] bg-white/[0.02] p-2.5">
                {r.title}
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard className="space-y-3">
          <StatusBadge status="unclear" count={unclearReqs.length} />
          <ul className="space-y-2 text-xs text-slate-300">
            {unclearReqs.map((r) => (
              <li key={r.id} className="rounded-lg border border-white/[0.05] bg-white/[0.02] p-2.5 space-y-1">
                <p className="font-medium text-white">{r.title}</p>
                <p className="text-slate-400">Awaiting clarification</p>
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard className="space-y-3">
          <StatusBadge status="missing" count={missingReqs.length} />
          <ul className="space-y-2 text-xs text-slate-300">
            {missingReqs.map((r) => (
              <li key={r.id} className="rounded-lg border border-white/[0.05] bg-white/[0.02] p-2.5 space-y-1">
                <p className="font-medium text-white">{r.title}</p>
                <p className="text-slate-400">Awaiting client response (To be confirmed)</p>
              </li>
            ))}
          </ul>
        </GlassCard>
      </div>

      {/* Client Clarification Response Form */}
      <GlassCard className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-4">
          <div>
            <h2 className="text-base font-semibold text-white">
              Questions Requiring Client Input
            </h2>
            <p className="text-xs text-slate-400">
              {viewMode === 'client'
                ? 'Provide your answers below and submit to update the project scope review.'
                : 'Previewing client response fields. Switch to Demo Client View to simulate client submission.'}
            </p>
          </div>
          <Badge variant="cyan">{answeredCount} answered</Badge>
        </div>

        <form onSubmit={handleSubmitClarification} className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            {questions.slice(0, 6).map((q) => (
              <div
                key={q.id}
                className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-4 space-y-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <Badge
                    variant={
                      q.priority === 'High'
                        ? 'rose'
                        : q.priority === 'Medium'
                        ? 'amber'
                        : 'cyan'
                    }
                  >
                    {q.priority} Priority
                  </Badge>
                  <span className="text-[11px] text-slate-500">{q.relatedRequirement}</span>
                </div>
                <p className="text-sm font-medium text-white">{q.question}</p>
                <Textarea
                  rows={2}
                  placeholder="Enter client clarification (leave blank if still To be confirmed)..."
                  value={responses[q.id] || ''}
                  onChange={(e) =>
                    setResponses((prev) => ({ ...prev, [q.id]: e.target.value }))
                  }
                />
              </div>
            ))}
          </div>

          <div className="flex justify-end pt-2">
            <Button
              type="submit"
              variant="primary"
              size="lg"
              disabled={submitting}
              icon={submitting ? Loader2 : Send}
              className={submitting ? '[&_svg:first-child]:animate-spin' : ''}
            >
              {submitting ? 'Submitting Clarification...' : 'Submit Clarification'}
            </Button>
          </div>
        </form>
      </GlassCard>

      {/* Versioned Scope Review History */}
      <GlassCard className="space-y-4">
        <div className="flex items-center gap-2 text-white">
          <History className="h-4 w-4 text-indigo-400" />
          <h2 className="text-base font-semibold">Versioned Scope Review Log</h2>
        </div>

        <div className="space-y-2.5">
          {versions.map((ver) => (
            <div
              key={ver.version}
              className="flex flex-col gap-2 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3.5 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant="indigo">{ver.version}</Badge>
                  <span className="text-xs font-semibold text-white">{ver.author}</span>
                  <span className="text-xs text-slate-500">• {ver.timestamp}</span>
                </div>
                <p className="text-xs text-slate-300">{ver.summary}</p>
              </div>
              <Badge variant="cyan">{ver.status}</Badge>
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
