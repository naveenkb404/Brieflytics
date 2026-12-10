import React, { useState, useMemo, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Search,
  ChevronDown,
  ChevronUp,
  Pencil,
  Check,
  X,
  ArrowRight,
  Quote,
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  MessageSquareText,
  Loader2,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  StatusBadge,
  Badge,
  Input,
  Textarea,
  Button,
} from '../components/ui';
import { WorkflowStepper } from '../components/workspace/WorkflowStepper';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

function RequirementCard({ req, onUpdate }) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [draftTitle, setDraftTitle] = useState(req.title);
  const [draftExplanation, setDraftExplanation] = useState(req.explanation);
  const [draftStatus, setDraftStatus] = useState(req.status);

  const handleSave = async () => {
    if (!draftTitle.trim() || saving) return;
    setSaving(true);
    try {
      await onUpdate(req.id, {
        title: draftTitle.trim(),
        explanation: draftExplanation.trim() || 'To be confirmed.',
        status: draftStatus,
      });
      setEditing(false);
      setExpanded(true);
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setDraftTitle(req.title);
    setDraftExplanation(req.explanation);
    setDraftStatus(req.status);
    setEditing(false);
  };

  return (
    <GlassCard padding="sm" className="transition-all duration-200 hover:border-white/15">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={req.status} />
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
              {req.category}
            </span>
            {req.status !== 'confirmed' && (
              <Badge variant="neutral" className="text-[10px]">
                {req.resolutionValue || 'To be confirmed'}
              </Badge>
            )}
          </div>
          <h3 className="text-sm font-semibold text-white sm:text-base">{req.title}</h3>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {!editing && (
            <button
              type="button"
              onClick={() => {
                setEditing(true);
                setExpanded(true);
              }}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.04] px-2.5 py-1.5 text-xs font-medium text-slate-300 transition-colors hover:border-cyan-400/35 hover:bg-white/[0.08] hover:text-white"
            >
              <Pencil className="h-3.5 w-3.5" />
              <span>Edit</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            aria-expanded={expanded}
            className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-white/10 bg-white/[0.04] px-2.5 py-1.5 text-xs font-medium text-slate-300 transition-colors hover:bg-white/[0.08] hover:text-white"
          >
            <span>{expanded ? 'Hide Evidence' : 'View Evidence'}</span>
            {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 space-y-3 border-t border-white/[0.06] pt-3.5">
          {editing ? (
            <div className="space-y-3 rounded-xl border border-cyan-400/20 bg-[#060914]/60 p-3.5">
              <Input
                label="Requirement Title"
                value={draftTitle}
                onChange={(e) => setDraftTitle(e.target.value)}
              />
              <div className="space-y-1.5">
                <label className="block text-xs font-medium uppercase tracking-wider text-slate-300">
                  Classification
                </label>
                <div className="flex flex-wrap gap-2">
                  {['confirmed', 'unclear', 'missing'].map((st) => (
                    <button
                      key={st}
                      type="button"
                      onClick={() => setDraftStatus(st)}
                      className={`cursor-pointer rounded-full transition-all ${
                        draftStatus === st ? 'ring-2 ring-cyan-400/60' : 'opacity-65 hover:opacity-100'
                      }`}
                    >
                      <StatusBadge status={st} />
                    </button>
                  ))}
                </div>
              </div>
              <Textarea
                label="Analysis Notes / Clarification"
                rows={3}
                value={draftExplanation}
                onChange={(e) => setDraftExplanation(e.target.value)}
              />
              <div className="flex items-center justify-end gap-2">
                <Button variant="ghost" size="sm" icon={X} onClick={handleCancel}>
                  Cancel
                </Button>
                <Button variant="primary" size="sm" icon={Check} onClick={handleSave} disabled={saving}>
                  {saving ? 'Saving...' : 'Save Changes'}
                </Button>
              </div>
            </div>
          ) : (
            <>
              {req.sourcePhrase ? (
                <div className="rounded-xl border border-white/[0.06] bg-[#060914]/65 p-3">
                  <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
                    <Quote className="h-3.5 w-3.5" />
                    <span>Original Source Phrase</span>
                  </div>
                  <p className="text-xs italic leading-relaxed text-slate-200 sm:text-sm">
                    &ldquo;{req.sourcePhrase}&rdquo;
                  </p>
                </div>
              ) : (
                <div className="rounded-xl border border-rose-500/20 bg-rose-500/[0.06] p-3">
                  <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-rose-300">
                    <AlertCircle className="h-3.5 w-3.5" />
                    <span>Not Provided in Request</span>
                  </div>
                  <p className="text-xs leading-relaxed text-slate-300">
                    No source quote exists because this detail was omitted from the client message.
                    Status: <strong className="text-rose-200">To be confirmed</strong>.
                  </p>
                </div>
              )}

              <p className="text-xs leading-relaxed text-slate-400 sm:text-sm">
                {req.explanation}
              </p>
            </>
          )}
        </div>
      )}
    </GlassCard>
  );
}

export function AnalysisPage() {
  const [searchParams] = useSearchParams();
  const projectIdParam = searchParams.get('projectId');
  const {
    activeProject,
    analysis,
    workspaceLoading,
    loadProjectWorkspace,
    updateRequirement,
  } = useBrief();
  const { showToast } = useToast();

  const [filter, setFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showOriginalRequest, setShowOriginalRequest] = useState(true);

  useEffect(() => {
    if (projectIdParam && activeProject?.id !== projectIdParam) {
      loadProjectWorkspace(projectIdParam).catch(() => {});
    }
  }, [projectIdParam, activeProject?.id, loadProjectWorkspace]);

  const handleUpdateReq = async (id, updates) => {
    try {
      await updateRequirement(id, updates);
      showToast('Requirement updated in database.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to update requirement.', 'warning');
    }
  };

  const counts = useMemo(() => {
    const reqs = analysis?.requirements || [];
    return {
      total: reqs.length,
      confirmed: reqs.filter((r) => r.status === 'confirmed').length,
      unclear: reqs.filter((r) => r.status === 'unclear').length,
      missing: reqs.filter((r) => r.status === 'missing').length,
    };
  }, [analysis]);

  const filteredRequirements = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return (analysis?.requirements || []).filter((req) => {
      const matchesStatus = filter === 'all' || req.status === filter;
      const matchesSearch =
        !q ||
        req.title.toLowerCase().includes(q) ||
        req.explanation.toLowerCase().includes(q) ||
        (req.sourcePhrase && req.sourcePhrase.toLowerCase().includes(q));
      return matchesStatus && matchesSearch;
    });
  }, [analysis, filter, searchQuery]);

  if (workspaceLoading) {
    return (
      <div className="space-y-8">
        <WorkflowStepper />
        <GlassCard className="flex items-center gap-3 text-sm text-slate-300">
          <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
          <span>Loading analysis from PostgreSQL...</span>
        </GlassCard>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="space-y-8">
        <WorkflowStepper />
        <GlassCard className="space-y-4 text-center py-10">
          <h2 className="text-lg font-semibold text-white">No Analysis Selected</h2>
          <p className="text-sm text-slate-400">
            Submit a client project request in the Brief Builder or open an existing project from Saved Briefs.
          </p>
          <div className="flex justify-center gap-3">
            <Link to="/workspace">
              <Button variant="primary">Create New Brief</Button>
            </Link>
            <Link to="/workspace/briefs">
              <Button variant="secondary">View Saved Briefs</Button>
            </Link>
          </div>
        </GlassCard>
      </div>
    );
  }

  const sections = [
    {
      key: 'confirmed',
      title: 'Confirmed Requirements',
      subtitle: 'Explicitly stated in the client request with direct quote evidence.',
      icon: CheckCircle2,
      accent: 'text-emerald-300',
      items: filteredRequirements.filter((r) => r.status === 'confirmed'),
    },
    {
      key: 'unclear',
      title: 'Unclear Requirements',
      subtitle: 'Mentioned by the client, but subjective or underspecified (To be confirmed).',
      icon: AlertTriangle,
      accent: 'text-amber-300',
      items: filteredRequirements.filter((r) => r.status === 'unclear'),
    },
    {
      key: 'missing',
      title: 'Missing Information',
      subtitle: 'Critical project decisions omitted from the request (To be confirmed).',
      icon: XCircle,
      accent: 'text-rose-300',
      items: filteredRequirements.filter((r) => r.status === 'missing'),
    },
  ].filter((sec) => filter === 'all' || filter === sec.key);

  return (
    <div className="space-y-8">
      <WorkflowStepper />

      <PageHeader
        eyebrow={activeProject?.project_name || 'Requirement Analysis'}
        title="Client Request Analysis"
        description="Review extracted requirements, inspect original source phrases, and resolve unclear or missing items before finalizing your project brief."
        actions={
          <div className="flex flex-wrap items-center gap-3">
            <Link to="/workspace">
              <Button variant="secondary" size="sm">
                New Request
              </Button>
            </Link>
            <Link to="/brief">
              <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
                Continue to Project Brief
              </Button>
            </Link>
          </div>
        }
      />

      {/* Summary Metrics Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <GlassCard padding="sm" className="space-y-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Analysis Status
          </p>
          <div className="flex items-center gap-2 pt-1">
            <Badge variant="cyan">{analysis.status || 'COMPLETED'}</Badge>
          </div>
          <p className="text-[11px] text-slate-500">Analyzed {analysis.analyzedAt}</p>
        </GlassCard>

        <GlassCard padding="sm" className="space-y-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Total Requirements
          </p>
          <p className="text-2xl font-bold text-white">{counts.total}</p>
          <p className="text-[11px] text-slate-500">Saved in PostgreSQL</p>
        </GlassCard>

        <GlassCard padding="sm" className="space-y-1 border-emerald-500/20">
          <StatusBadge status="confirmed" />
          <p className="text-2xl font-bold text-white pt-1">{counts.confirmed}</p>
          <p className="text-[11px] text-slate-400">Backed by source quotes</p>
        </GlassCard>

        <GlassCard padding="sm" className="space-y-1 border-amber-500/20">
          <StatusBadge status="unclear" />
          <p className="text-2xl font-bold text-white pt-1">{counts.unclear}</p>
          <p className="text-[11px] text-slate-400">Needs client clarification</p>
        </GlassCard>

        <GlassCard padding="sm" className="space-y-1 border-rose-500/20">
          <StatusBadge status="missing" />
          <p className="text-2xl font-bold text-white pt-1">{counts.missing}</p>
          <p className="text-[11px] text-slate-400">Not provided yet</p>
        </GlassCard>
      </div>

      {/* Original Client Request Card */}
      <GlassCard padding="sm" className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-300">
            <MessageSquareText className="h-4 w-4" />
            <span>Original Client Request</span>
          </div>
          <button
            type="button"
            onClick={() => setShowOriginalRequest((prev) => !prev)}
            className="cursor-pointer text-xs font-medium text-slate-400 hover:text-white"
          >
            {showOriginalRequest ? 'Collapse' : 'Expand'}
          </button>
        </div>
        {showOriginalRequest && (
          <p className="rounded-xl border border-white/[0.06] bg-[#060914]/70 p-4 text-sm leading-relaxed text-slate-300">
            {analysis.originalRequest}
          </p>
        )}
      </GlassCard>

      {/* Filter & Search Bar */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setFilter('all')}
            className={`cursor-pointer rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors ${
              filter === 'all'
                ? 'border-cyan-400/50 bg-cyan-400/15 text-cyan-200'
                : 'border-white/10 bg-white/[0.04] text-slate-400 hover:text-white'
            }`}
          >
            All ({counts.total})
          </button>
          <button type="button" onClick={() => setFilter('confirmed')} className="cursor-pointer">
            <StatusBadge
              status="confirmed"
              count={counts.confirmed}
              className={filter === 'confirmed' ? 'ring-2 ring-emerald-400/45' : ''}
            />
          </button>
          <button type="button" onClick={() => setFilter('unclear')} className="cursor-pointer">
            <StatusBadge
              status="unclear"
              count={counts.unclear}
              className={filter === 'unclear' ? 'ring-2 ring-amber-400/45' : ''}
            />
          </button>
          <button type="button" onClick={() => setFilter('missing')} className="cursor-pointer">
            <StatusBadge
              status="missing"
              count={counts.missing}
              className={filter === 'missing' ? 'ring-2 ring-rose-400/45' : ''}
            />
          </button>
        </div>

        <div className="w-full sm:w-72">
          <Input
            icon={Search}
            placeholder="Search requirements or quotes..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
      </div>

      {/* Three Separate Classification Sections */}
      <div className="space-y-8">
        {sections.map((section) => {
          const Icon = section.icon;
          return (
            <section key={section.key} className="space-y-3">
              <div className="flex flex-col gap-1 border-b border-white/[0.06] pb-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-2.5">
                  <Icon className={`h-5 w-5 ${section.accent}`} />
                  <h2 className="text-lg font-semibold text-white">{section.title}</h2>
                  <Badge variant="neutral">{section.items.length}</Badge>
                </div>
                <p className="text-xs text-slate-400">{section.subtitle}</p>
              </div>

              {section.items.length > 0 ? (
                <div className="grid gap-3">
                  {section.items.map((req) => (
                    <RequirementCard key={req.id} req={req} onUpdate={handleUpdateReq} />
                  ))}
                </div>
              ) : (
                <GlassCard padding="sm" className="text-center text-xs text-slate-400">
                  No requirements match your current search or filter in this section.
                </GlassCard>
              )}
            </section>
          );
        })}
      </div>

      {/* Bottom Continue CTA */}
      <div className="flex flex-col items-center justify-between gap-4 border-t border-white/[0.08] pt-6 sm:flex-row">
        <p className="text-xs text-slate-400">
          All edits are persisted directly to your PostgreSQL project workspace.
        </p>
        <Link to="/brief">
          <Button variant="primary" size="lg" rightIcon={ArrowRight} className="group">
            Continue to Project Brief
          </Button>
        </Link>
      </div>
    </div>
  );
}
