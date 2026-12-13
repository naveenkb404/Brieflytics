import React, { useMemo, useState } from 'react';
import {
  CheckCircle2,
  GitBranchPlus,
  Loader2,
  Quote,
  AlertTriangle,
  ShieldAlert,
  Sparkles,
  ArrowRight,
} from 'lucide-react';
import { GlassCard, Badge, Button, Textarea } from '../ui';
import { useToast } from '../../context/ToastContext';
import { applyClarificationToScope } from '../../lib/clarificationApi';

const TARGET_SECTIONS = [
  { value: '', label: 'Auto-detect from requirement/question' },
  { value: 'timeline', label: 'Timeline' },
  { value: 'budget', label: 'Budget (Scope Boundaries)' },
  { value: 'responsibilities', label: 'Content & Team Responsibilities' },
  { value: 'technical_constraints', label: 'Technical Constraints' },
  { value: 'definition_of_done', label: 'Definition of Done' },
  { value: 'scope_boundaries', label: 'Scope Boundaries' },
  {
    value: 'supplementary_clarification',
    label: 'Supplementary Evidence Only (Do Not Modify Brief)',
  },
];

const APP_STATUS_META = {
  PENDING_APPLICATION: { label: 'Pending Application', variant: 'amber' },
  APPLIED: { label: 'Applied to Scope', variant: 'emerald' },
};

function formatSectionHint(sectionValue, markAsScopeChange) {
  if (markAsScopeChange) {
    return 'Will be flagged as a Scope Change in Scope Boundaries and recorded in a new ScopeVersion.';
  }
  if (sectionValue === 'supplementary_clarification') {
    return 'Will be recorded as approved supplementary evidence in a new ScopeVersion without modifying Project Brief text.';
  }
  if (!sectionValue) {
    return 'Will automatically update the matching Project Brief section (or Definition of Done) and create a new ScopeVersion.';
  }
  return `Will update the "${sectionValue.replace(/_/g, ' ')}" section of the Project Brief and create a new ScopeVersion.`;
}

function describeApplyError(err) {
  if (!err) return 'Failed to apply clarification.';
  if (err.status === 401) {
    return 'Your session has expired. Please sign in again to apply scope changes.';
  }
  if (err.status === 403) {
    return 'Permission denied. Only the project owner can apply clarifications to scope.';
  }
  if (err.status === 404) {
    return 'The approved clarification or Project Brief could not be found.';
  }
  if (err.status === 409) {
    return (
      err.message ||
      'Conflict: this clarification has already been applied or is not approved.'
    );
  }
  return err.message || 'Server error while applying clarification to scope.';
}

export function ApprovedClarificationsPanel({
  approvedClarifications = [],
  requirements = [],
  questions = [],
  loading = false,
  error = '',
  onApplied,
}) {
  const { showToast } = useToast();

  const [filter, setFilter] = useState('ALL');
  const [sectionById, setSectionById] = useState({});
  const [scopeChangeById, setScopeChangeById] = useState({});
  const [notesById, setNotesById] = useState({});
  const [confirmingId, setConfirmingId] = useState(null);
  const [applyingId, setApplyingId] = useState(null);
  const [applyErrorById, setApplyErrorById] = useState({});
  const [lastResultById, setLastResultById] = useState({});

  const reqById = useMemo(
    () => new Map(requirements.map((r) => [r.id, r])),
    [requirements]
  );
  const questionById = useMemo(
    () => new Map(questions.map((q) => [q.id, q])),
    [questions]
  );

  const filteredItems = useMemo(() => {
    if (filter === 'ALL') return approvedClarifications;
    return approvedClarifications.filter(
      (item) => item.application_status === filter
    );
  }, [approvedClarifications, filter]);

  const pendingCount = useMemo(
    () =>
      approvedClarifications.filter(
        (i) => i.application_status === 'PENDING_APPLICATION'
      ).length,
    [approvedClarifications]
  );
  const appliedCount = useMemo(
    () =>
      approvedClarifications.filter((i) => i.application_status === 'APPLIED')
        .length,
    [approvedClarifications]
  );

  const handleApply = async (item) => {
    if (applyingId) return;
    setApplyingId(item.id);
    setApplyErrorById((prev) => ({ ...prev, [item.id]: '' }));

    try {
      const targetSection = sectionById[item.id] || null;
      const markAsScopeChange = Boolean(scopeChangeById[item.id]);
      const notes = (notesById[item.id] || '').trim() || null;

      const result = await applyClarificationToScope(item.response_id, {
        target_section: targetSection,
        mark_as_scope_change: markAsScopeChange,
        create_checklist_item: false,
        notes,
      });

      setConfirmingId(null);
      setLastResultById((prev) => ({ ...prev, [item.id]: result }));
      showToast(
        `Clarification applied — Scope Version v${result.scope_version.version_number} created.`,
        'success'
      );
      await onApplied?.(result);
    } catch (err) {
      const msg = describeApplyError(err);
      setApplyErrorById((prev) => ({ ...prev, [item.id]: msg }));
      showToast(msg, 'warning');
    } finally {
      setApplyingId(null);
    }
  };

  if (loading) {
    return (
      <GlassCard className="flex items-center justify-center gap-2 py-10 text-sm text-slate-300">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
        <span>Loading approved clarifications...</span>
      </GlassCard>
    );
  }

  return (
    <div className="space-y-6">
      <GlassCard className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] pb-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              <h2 className="text-base font-semibold text-white">
                Approved Clarifications &amp; Scope Application
              </h2>
            </div>
            <p className="text-xs text-slate-400">
              Review developer-approved client clarifications and apply them transactionally to create a new immutable Scope Version.
            </p>
          </div>

          <div
            role="group"
            aria-label="Filter approved clarifications"
            className="flex flex-wrap items-center gap-1.5"
          >
            {[
              { key: 'ALL', label: `All (${approvedClarifications.length})` },
              {
                key: 'PENDING_APPLICATION',
                label: `Pending (${pendingCount})`,
              },
              { key: 'APPLIED', label: `Applied (${appliedCount})` },
            ].map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setFilter(tab.key)}
                className={`cursor-pointer rounded-xl px-3 py-1.5 text-xs font-medium transition ${
                  filter === tab.key
                    ? 'border border-cyan-400/40 bg-cyan-500/15 text-cyan-200'
                    : 'border border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.06]'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {filteredItems.length === 0 ? (
          <p className="py-6 text-center text-xs text-slate-400">
            {approvedClarifications.length === 0
              ? 'No approved clarifications yet. Approve a client response in the Responses & Audit tab first.'
              : 'No clarifications match the selected filter.'}
          </p>
        ) : (
          <div className="space-y-4">
            {filteredItems.map((item) => {
              const statusMeta = APP_STATUS_META[item.application_status] || {
                label: item.application_status,
                variant: 'neutral',
              };
              const linkedReq = item.requirement_id
                ? reqById.get(item.requirement_id)
                : null;
              const linkedQuestion = item.question_id
                ? questionById.get(item.question_id)
                : null;
              const originalTitle =
                linkedReq?.title ||
                item.audit_metadata?.original_title ||
                linkedQuestion?.question ||
                'Client Clarification';
              const originalExcerpt =
                item.original_source_excerpt || linkedReq?.sourcePhrase || null;
              const isPending =
                item.application_status === 'PENDING_APPLICATION';
              const selectedSection = sectionById[item.id] || '';
              const markScopeChange = Boolean(scopeChangeById[item.id]);
              const isConfirming = confirmingId === item.id;
              const isApplying = applyingId === item.id;
              const itemError = applyErrorById[item.id];
              const lastResult = lastResultById[item.id];

              return (
                <div
                  key={item.id}
                  className="space-y-4 rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-white">
                          {originalTitle}
                        </span>
                        <Badge variant={statusMeta.variant}>
                          {statusMeta.label}
                        </Badge>
                        {item.is_scope_change && (
                          <Badge variant="rose">Scope Change</Badge>
                        )}
                        {item.target_section && (
                          <Badge variant="indigo">
                            Section: {item.target_section.replace(/_/g, ' ')}
                          </Badge>
                        )}
                      </div>
                      <p className="text-xs text-slate-400">
                        Approved {new Date(item.approved_at).toLocaleString()}
                        {item.approved_by_id
                          ? ` • Approver ${String(item.approved_by_id).slice(0, 8)}`
                          : ''}
                        {item.applied_at
                          ? ` • Applied ${new Date(item.applied_at).toLocaleString()}`
                          : ''}
                      </p>
                    </div>

                    {lastResult && (
                      <Badge variant="emerald">
                        Resulting Version v{lastResult.scope_version.version_number}
                      </Badge>
                    )}
                  </div>

                  {/* Side-by-side Original Evidence vs Approved Answer */}
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="space-y-1.5 rounded-xl border border-white/[0.06] bg-black/20 p-3">
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        <Quote className="h-3.5 w-3.5 text-cyan-400" />
                        <span>Original Evidence (Preserved)</span>
                      </div>
                      {originalExcerpt ? (
                        <p className="text-xs italic text-slate-300">
                          &ldquo;{originalExcerpt}&rdquo;
                        </p>
                      ) : (
                        <p className="text-xs text-slate-500">
                          No original source excerpt (missing or supplementary item).
                        </p>
                      )}
                      {item.audit_metadata?.original_classification && (
                        <Badge variant="neutral">
                          Original: {item.audit_metadata.original_classification}
                        </Badge>
                      )}
                    </div>

                    <div className="space-y-1.5 rounded-xl border border-emerald-400/20 bg-emerald-500/[0.05] p-3">
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                        <Sparkles className="h-3.5 w-3.5" />
                        <span>Approved Client Clarification</span>
                      </div>
                      <p className="text-sm text-white">{item.approved_text}</p>
                    </div>
                  </div>

                  {isPending && (
                    <div className="space-y-3 rounded-xl border border-white/[0.06] bg-white/[0.015] p-3.5">
                      <div className="grid gap-3 sm:grid-cols-2">
                        <div className="space-y-1.5">
                          <label
                            htmlFor={`target-section-${item.id}`}
                            className="block text-xs font-medium uppercase tracking-wider text-slate-300"
                          >
                            Target Scope Section
                          </label>
                          <select
                            id={`target-section-${item.id}`}
                            value={selectedSection}
                            onChange={(e) =>
                              setSectionById((prev) => ({
                                ...prev,
                                [item.id]: e.target.value,
                              }))
                            }
                            disabled={isApplying}
                            className="w-full rounded-xl border border-white/10 bg-[#0b1225] px-3 py-2 text-xs text-slate-100 focus:border-cyan-400/60 focus:outline-none"
                          >
                            {TARGET_SECTIONS.map((sec) => (
                              <option key={sec.value} value={sec.value}>
                                {sec.label}
                              </option>
                            ))}
                          </select>
                        </div>

                        <div className="flex items-end pb-1">
                          <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                            <input
                              type="checkbox"
                              checked={markScopeChange}
                              disabled={isApplying}
                              onChange={(e) =>
                                setScopeChangeById((prev) => ({
                                  ...prev,
                                  [item.id]: e.target.checked,
                                }))
                              }
                              className="rounded border-white/20 bg-transparent text-rose-400 focus:ring-rose-400/40"
                            />
                            <span>Flag as Scope Change</span>
                          </label>
                        </div>
                      </div>

                      <p className="text-xs text-slate-400">
                        {formatSectionHint(selectedSection, markScopeChange)}
                      </p>

                      <Textarea
                        label="Application Notes (Optional)"
                        rows={2}
                        disabled={isApplying}
                        value={notesById[item.id] || ''}
                        onChange={(e) =>
                          setNotesById((prev) => ({
                            ...prev,
                            [item.id]: e.target.value,
                          }))
                        }
                        placeholder="Record rationale for applying this clarification..."
                      />

                      {itemError && (
                        <div
                          role="alert"
                          className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-2.5 text-xs text-rose-300"
                        >
                          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                          <span>{itemError}</span>
                        </div>
                      )}

                      {isConfirming ? (
                        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 p-3">
                          <div className="flex items-center gap-2 text-xs text-amber-200">
                            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
                            <span>
                              Confirm applying this clarification to project scope? A new immutable Scope Version will be created.
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <Button
                              type="button"
                              variant="secondary"
                              size="sm"
                              disabled={isApplying}
                              onClick={() => setConfirmingId(null)}
                            >
                              Cancel
                            </Button>
                            <Button
                              type="button"
                              variant="primary"
                              size="sm"
                              disabled={isApplying}
                              icon={isApplying ? Loader2 : ArrowRight}
                              className={
                                isApplying ? '[&_svg:first-child]:animate-spin' : ''
                              }
                              onClick={() => handleApply(item)}
                            >
                              {isApplying
                                ? 'Applying...'
                                : 'Confirm Apply to Scope'}
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex justify-end">
                          <Button
                            type="button"
                            variant="primary"
                            size="sm"
                            icon={GitBranchPlus}
                            disabled={Boolean(applyingId)}
                            onClick={() => setConfirmingId(item.id)}
                          >
                            Apply to Scope
                          </Button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
