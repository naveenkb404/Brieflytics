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
  Link2,
  Copy,
  Check,
  ClipboardList,
  MessageSquareCheck,
  CheckSquare,
  GitCommitHorizontal,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  Badge,
  StatusBadge,
  Textarea,
  Button,
} from '../components/ui';
import { ClarificationFormBuilder } from '../components/clarification/ClarificationFormBuilder';
import { ClarificationReviewPanel } from '../components/clarification/ClarificationReviewPanel';
import { ApprovedClarificationsPanel } from '../components/clarification/ApprovedClarificationsPanel';
import { ScopeVersionHistoryPanel } from '../components/clarification/ScopeVersionHistoryPanel';
import { ClarificationTraceabilityPanel } from '../components/clarification/ClarificationTraceabilityPanel';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';
import { apiFetch } from '../lib/api';
import {
  getClarificationTraceability,
  listApprovedClarifications,
  listClarificationAudit,
  listClarificationForms,
  listClarificationResponses,
  listProjectScopeVersions,
} from '../lib/clarificationApi';

const AGREEMENT_STATUSES = [
  { label: 'awaiting_clarification', display: 'Awaiting Clarification', variant: 'amber' },
  { label: 'ready_for_review', display: 'Ready for Review', variant: 'cyan' },
  { label: 'changes_requested', display: 'Changes Requested', variant: 'rose' },
  { label: 'agreed', display: 'Agreed', variant: 'emerald' },
];

export function AlignmentPortalPage() {
  const { activeProject, analysis, briefDoc, questions, loadProjectWorkspace } = useBrief();
  const { showToast } = useToast();

  const [viewMode, setViewMode] = useState('client');
  const [activeTab, setActiveTab] = useState('overview');
  const [alignments, setAlignments] = useState([]);
  const [versions, setVersions] = useState([]);
  const [clarificationForms, setClarificationForms] = useState([]);
  const [clarificationSubmissions, setClarificationSubmissions] = useState([]);
  const [clarificationAudit, setClarificationAudit] = useState([]);
  const [approvedClarifications, setApprovedClarifications] = useState([]);
  const [scopeVersions, setScopeVersions] = useState([]);
  const [traceability, setTraceability] = useState([]);
  const [clarificationLoading, setClarificationLoading] = useState(false);
  const [clarificationError, setClarificationError] = useState('');
  const [shareToken, setShareToken] = useState('');
  const [copiedToken, setCopiedToken] = useState(false);
  const [responses, setResponses] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [creatingLink, setCreatingLink] = useState(false);

  const loadClarificationData = React.useCallback(async (projectId) => {
    if (!projectId) return;
    setClarificationLoading(true);
    setClarificationError('');
    try {
      const [
        formsRes,
        responsesRes,
        auditRes,
        approvedRes,
        versionsRes,
        traceRes,
      ] = await Promise.all([
        listClarificationForms(projectId),
        listClarificationResponses(projectId),
        listClarificationAudit(projectId),
        listApprovedClarifications(projectId),
        listProjectScopeVersions(projectId),
        getClarificationTraceability(projectId),
      ]);
      setClarificationForms(Array.isArray(formsRes) ? formsRes : []);
      setClarificationSubmissions(Array.isArray(responsesRes) ? responsesRes : []);
      setClarificationAudit(Array.isArray(auditRes) ? auditRes : []);
      setApprovedClarifications(Array.isArray(approvedRes) ? approvedRes : []);
      setScopeVersions(Array.isArray(versionsRes) ? versionsRes : []);
      setTraceability(Array.isArray(traceRes) ? traceRes : []);
    } catch (err) {
      setClarificationError(err.message || 'Failed to load clarification data.');
    } finally {
      setClarificationLoading(false);
    }
  }, []);

  useEffect(() => {
    setShareToken('');
    if (!activeProject?.id) return;
    let active = true;
    apiFetch(`/api/v1/projects/${activeProject.id}/alignment`)
      .then((res) => {
        if (!active) return;
        setAlignments(res?.alignments || []);
        setVersions(res?.versions || []);
      })
      .catch(() => {});
    loadClarificationData(activeProject.id);
    return () => {
      active = false;
    };
  }, [activeProject?.id, loadClarificationData]);

  if (!activeProject?.id) {
    return (
      <GlassCard className="space-y-4 py-10 text-center">
        <h2 className="text-lg font-semibold text-white">No Active Project</h2>
        <p className="text-sm text-slate-400">
          Analyze a project request first to open the Client Alignment Portal.
        </p>
        <Link to="/workspace" className="inline-block">
          <Button variant="primary">Create New Brief</Button>
        </Link>
      </GlassCard>
    );
  }

  const latestAlignment = alignments[0] || null;
  const currentStatusKey = latestAlignment?.status || 'awaiting_clarification';
  const currentStatusMeta =
    AGREEMENT_STATUSES.find((s) => s.label === currentStatusKey) || AGREEMENT_STATUSES[0];

  const confirmedReqs = (analysis?.requirements || []).filter((r) => r.status === 'confirmed');
  const unclearReqs = (analysis?.requirements || []).filter((r) => r.status === 'unclear');
  const missingReqs = (analysis?.requirements || []).filter((r) => r.status === 'missing');
  const answeredCount = Object.values(responses).filter((v) => v && v.trim().length > 0).length;

  const handleGenerateShareLink = async () => {
    if (creatingLink) return;
    setCreatingLink(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/alignment`, {
        method: 'POST',
        body: { brief_id: briefDoc.id, expires_in_days: 7, revoke_existing: true },
      });
      setShareToken(res.share_token);
      setAlignments((prev) => [res.alignment, ...prev]);
      showToast('Secure share link generated (token hashed in PostgreSQL).', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to generate alignment link.', 'warning');
    } finally {
      setCreatingLink(false);
    }
  };

  const handleCopyToken = async () => {
    if (!shareToken) return;
    try {
      await navigator.clipboard.writeText(shareToken);
    } catch {
      // ignore
    }
    setCopiedToken(true);
    showToast('Share token copied to clipboard.', 'success');
    setTimeout(() => setCopiedToken(false), 2000);
  };

  const handleSubmitClarification = async (e) => {
    e.preventDefault();
    if (answeredCount === 0) {
      showToast('Please enter at least one clarification response before submitting.', 'warning');
      return;
    }
    setSubmitting(true);
    try {
      let tokenToUse = shareToken;
      if (!tokenToUse) {
        const created = await apiFetch(`/api/v1/projects/${activeProject.id}/alignment`, {
          method: 'POST',
          body: { brief_id: briefDoc.id, expires_in_days: 7, revoke_existing: true },
        });
        tokenToUse = created.share_token;
        setShareToken(tokenToUse);
      }

      const payloadResponses = Object.entries(responses)
        .filter(([, text]) => text && text.trim())
        .map(([questionId, text]) => ({
          question_id: questionId,
          response_text: text.trim(),
        }));

      await apiFetch(`/api/v1/alignment/${tokenToUse}/responses`, {
        method: 'POST',
        body: { responses: payloadResponses },
      });

      await apiFetch(`/api/v1/alignment/${tokenToUse}/submit`, {
        method: 'POST',
        body: {
          status: 'ready_for_review',
          notes: `Submitted ${payloadResponses.length} clarification response(s).`,
        },
      });

      const refreshed = await apiFetch(`/api/v1/projects/${activeProject.id}/alignment`);
      setAlignments(refreshed?.alignments || []);
      setVersions(refreshed?.versions || []);
      showToast('Clarifications saved to PostgreSQL — status set to Ready for Review.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to submit clarifications.', 'warning');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Shared Alignment Portal"
        title="Client Alignment & Scope Review"
        description="Generate secure share tokens, collect stakeholder responses, and track versioned scope sign-off in PostgreSQL."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              icon={creatingLink ? Loader2 : Link2}
              onClick={handleGenerateShareLink}
              disabled={creatingLink}
            >
              {creatingLink ? 'Generating...' : 'Generate Share Token'}
            </Button>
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
                <span>Client View</span>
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
          </div>
        }
      />

      {shareToken && (
        <GlassCard padding="sm" className="flex flex-wrap items-center justify-between gap-3 border-cyan-400/30 bg-cyan-500/[0.06]">
          <div className="text-xs text-cyan-100">
            <strong>Active Share Token (shown once):</strong>{' '}
            <code className="rounded bg-black/30 px-2 py-0.5 text-cyan-300">{shareToken}</code>
          </div>
          <Button variant="secondary" size="sm" icon={copiedToken ? Check : Copy} onClick={handleCopyToken}>
            {copiedToken ? 'Copied' : 'Copy Token'}
          </Button>
        </GlassCard>
      )}

      <GlassCard padding="sm" className="flex flex-wrap items-center justify-between gap-3 border-amber-400/25 bg-amber-500/[0.05]">
        <div className="flex items-center gap-2.5 text-xs text-amber-200">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            <strong>Non-Binding Alignment Record:</strong> Status updates and scope confirmations in this portal are for project alignment only and do not constitute a legally binding contract.
          </span>
        </div>
        <Badge variant={currentStatusMeta.variant}>{currentStatusMeta.display}</Badge>
      </GlassCard>

      {/* Portal Section Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-white/[0.08] pb-3">
        <button
          type="button"
          onClick={() => setActiveTab('overview')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'overview'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <Users className="h-3.5 w-3.5" />
          <span>Overview &amp; Alignment</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('builder')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'builder'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <ClipboardList className="h-3.5 w-3.5" />
          <span>Clarification Form Builder ({clarificationForms.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('responses')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'responses'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <MessageSquareCheck className="h-3.5 w-3.5" />
          <span>Client Responses &amp; Audit ({clarificationSubmissions.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('approved')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'approved'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <CheckSquare className="h-3.5 w-3.5" />
          <span>Approved &amp; Apply ({approvedClarifications.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('versions')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'versions'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <History className="h-3.5 w-3.5" />
          <span>Scope Versions ({scopeVersions.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('traceability')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium transition ${
            activeTab === 'traceability'
              ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
              : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
          }`}
        >
          <GitCommitHorizontal className="h-3.5 w-3.5" />
          <span>Traceability ({traceability.length})</span>
        </button>
      </div>

      {activeTab === 'builder' ? (
        <ClarificationFormBuilder
          projectId={activeProject.id}
          briefId={briefDoc?.id || null}
          questions={questions}
          requirements={analysis?.requirements || []}
          forms={clarificationForms}
          onFormsUpdated={(updatedForm, isReplace = false) => {
            setClarificationForms((prev) =>
              isReplace
                ? prev.map((f) => (f.id === updatedForm.id ? updatedForm : f))
                : [updatedForm, ...prev]
            );
          }}
        />
      ) : activeTab === 'responses' ? (
        <ClarificationReviewPanel
          submissions={clarificationSubmissions}
          auditLogs={clarificationAudit}
          forms={clarificationForms}
          questions={questions}
          requirements={analysis?.requirements || []}
          loading={clarificationLoading}
          onReviewCompleted={() => loadClarificationData(activeProject.id)}
        />
      ) : activeTab === 'approved' ? (
        <ApprovedClarificationsPanel
          approvedClarifications={approvedClarifications}
          requirements={analysis?.requirements || []}
          questions={questions}
          loading={clarificationLoading}
          error={clarificationError}
          onApplied={async () => {
            await Promise.all([
              loadClarificationData(activeProject.id),
              loadProjectWorkspace(activeProject.id),
            ]);
          }}
        />
      ) : activeTab === 'versions' ? (
        <ScopeVersionHistoryPanel
          versions={scopeVersions}
          loading={clarificationLoading}
          error={clarificationError}
        />
      ) : activeTab === 'traceability' ? (
        <ClarificationTraceabilityPanel
          traceability={traceability}
          loading={clarificationLoading}
          error={clarificationError}
        />
      ) : (
        <>

      <div className="grid gap-6 lg:grid-cols-12">
        <GlassCard className="lg:col-span-8 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                Active Project Brief
              </p>
              <h2 className="text-lg font-bold text-white">{activeProject.project_name}</h2>
            </div>
            <Badge variant={currentStatusMeta.variant}>{currentStatusMeta.display}</Badge>
          </div>
          <p className="text-sm leading-relaxed text-slate-300">{briefDoc.projectOverview}</p>
        </GlassCard>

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
          </div>
          <Link to="/sow" className="block pt-1">
            <Button variant="secondary" size="sm" rightIcon={ArrowRight} className="w-full group">
              Proceed to SoW Draft
            </Button>
          </Link>
        </GlassCard>
      </div>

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

      <GlassCard className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-4">
          <div>
            <h2 className="text-base font-semibold text-white">Questions Requiring Client Input</h2>
            <p className="text-xs text-slate-400">
              {viewMode === 'client'
                ? 'Provide your answers below and submit to persist responses and create a new scope version.'
                : 'Previewing client response fields.'}
            </p>
          </div>
          <Badge variant="cyan">{answeredCount} answered</Badge>
        </div>

        <form onSubmit={handleSubmitClarification} className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            {questions.map((q) => (
              <div key={q.id} className="space-y-2.5 rounded-xl border border-white/[0.06] bg-white/[0.02] p-4">
                <div className="flex items-center justify-between gap-2">
                  <Badge variant={q.priority === 'High' ? 'rose' : q.priority === 'Medium' ? 'amber' : 'cyan'}>
                    {q.priority} Priority
                  </Badge>
                  <span className="text-[11px] text-slate-500">{q.relatedRequirement}</span>
                </div>
                <p className="text-sm font-medium text-white">{q.question}</p>
                <Textarea
                  rows={2}
                  placeholder="Enter client clarification (leave blank if still To be confirmed)..."
                  value={responses[q.id] || ''}
                  onChange={(e) => setResponses((prev) => ({ ...prev, [q.id]: e.target.value }))}
                />
              </div>
            ))}
          </div>

          <div className="flex justify-end pt-2">
            <Button
              type="submit"
              variant="primary"
              size="lg"
              disabled={submitting || questions.length === 0}
              icon={submitting ? Loader2 : Send}
              className={submitting ? '[&_svg:first-child]:animate-spin' : ''}
            >
              {submitting ? 'Submitting Clarification...' : 'Submit Clarification'}
            </Button>
          </div>
        </form>
      </GlassCard>

      <GlassCard className="space-y-4">
        <div className="flex items-center gap-2 text-white">
          <History className="h-4 w-4 text-indigo-400" />
          <h2 className="text-base font-semibold">Versioned Scope Review Log</h2>
        </div>

        {versions.length === 0 ? (
          <p className="text-xs text-slate-400">No scope versions recorded yet.</p>
        ) : (
          <div className="space-y-2.5">
            {versions.map((ver) => (
              <div
                key={ver.id}
                className="flex flex-col gap-2 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3.5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="indigo">v{ver.version_number}.0</Badge>
                    <span className="text-xs text-slate-400">
                      {new Date(ver.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">
                    {ver.version_snapshot?.notes || ver.version_snapshot?.project_overview || 'Scope snapshot'}
                  </p>
                </div>
                <Badge variant="cyan">{ver.version_snapshot?.alignment_status || 'snapshot'}</Badge>
              </div>
            ))}
          </div>
        )}
      </GlassCard>
        </>
      )}
    </div>
  );
}
