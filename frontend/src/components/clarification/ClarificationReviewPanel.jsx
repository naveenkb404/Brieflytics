import React, { useMemo, useState } from 'react';
import {
  CheckCircle2,
  XCircle,
  MessageSquareWarning,
  History,
  Lock,
  Loader2,
  UserCheck,
  Quote,
} from 'lucide-react';
import { GlassCard, Badge, Button, Textarea } from '../ui';
import { useToast } from '../../context/ToastContext';
import { reviewClarificationResponse } from '../../lib/clarificationApi';

const REVIEW_STATUS_META = {
  PENDING_REVIEW: { label: 'Pending Review', variant: 'amber' },
  APPROVED: { label: 'Approved', variant: 'emerald' },
  REJECTED: { label: 'Rejected', variant: 'rose' },
  NEEDS_CLARIFICATION: { label: 'Needs Clarification', variant: 'cyan' },
};

const SUBMISSION_STATUS_META = {
  PENDING_REVIEW: { label: 'Pending Review', variant: 'amber' },
  PARTIALLY_REVIEWED: { label: 'Partially Reviewed', variant: 'cyan' },
  REVIEWED: { label: 'Reviewed', variant: 'emerald' },
};

const AUDIT_ACTION_META = {
  APPROVED: { label: 'Approved', variant: 'emerald' },
  REJECTED: { label: 'Rejected', variant: 'rose' },
  REQUESTED_CLARIFICATION: { label: 'Requested Clarification', variant: 'cyan' },
};

export function ClarificationReviewPanel({
  submissions = [],
  auditLogs = [],
  forms = [],
  questions = [],
  requirements = [],
  loading = false,
  onReviewCompleted,
}) {
  const { showToast } = useToast();

  const [notesByResponse, setNotesByResponse] = useState({});
  const [confirming, setConfirming] = useState(null); // { responseId, action }
  const [submittingId, setSubmittingId] = useState(null);

  const reqById = useMemo(
    () => new Map(requirements.map((r) => [r.id, r])),
    [requirements]
  );
  const questionById = useMemo(
    () => new Map(questions.map((q) => [q.id, q])),
    [questions]
  );
  const formItemById = useMemo(() => {
    const map = new Map();
    for (const form of forms) {
      for (const item of form.items || []) {
        map.set(item.id, item);
      }
    }
    return map;
  }, [forms]);

  const handleSubmitDecision = async (responseId, action) => {
    if (submittingId) return;
    setSubmittingId(responseId);
    try {
      const notes = (notesByResponse[responseId] || '').trim() || null;
      const updated = await reviewClarificationResponse(responseId, {
        action,
        notes,
      });
      setConfirming(null);
      showToast(`Response marked as ${updated.review_status}.`, 'success');
      await onReviewCompleted?.(updated);
    } catch (err) {
      showToast(err.message || 'Failed to record review decision.', 'warning');
    } finally {
      setSubmittingId(null);
    }
  };

  if (loading) {
    return (
      <GlassCard className="flex items-center justify-center gap-2 py-10 text-sm text-slate-300">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
        <span>Loading client clarification responses...</span>
      </GlassCard>
    );
  }

  return (
    <div className="space-y-6">
      {/* Submissions & Responses */}
      <GlassCard className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
          <div className="flex items-center gap-2">
            <UserCheck className="h-4 w-4 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">
              Client Clarification Submissions
            </h2>
          </div>
          <Badge variant="neutral">{submissions.length} submissions</Badge>
        </div>

        {submissions.length === 0 ? (
          <p className="py-4 text-xs text-slate-400">
            No client clarification responses have been submitted yet. Generate and publish a form to collect client input.
          </p>
        ) : (
          <div className="space-y-5">
            {submissions.map((sub) => {
              const subMeta = SUBMISSION_STATUS_META[sub.status] || {
                label: sub.status,
                variant: 'neutral',
              };
              return (
                <div
                  key={sub.id}
                  className="space-y-4 rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
                    <div className="space-y-0.5">
                      <p className="text-sm font-semibold text-white">
                        {sub.respondent_name || 'Client Respondent'}
                        {sub.respondent_email && (
                          <span className="ml-2 text-xs font-normal text-slate-400">
                            ({sub.respondent_email})
                          </span>
                        )}
                      </p>
                      <p className="text-xs text-slate-400">
                        Submitted {new Date(sub.submitted_at).toLocaleString()}
                      </p>
                    </div>
                    <Badge variant={subMeta.variant}>{subMeta.label}</Badge>
                  </div>

                  <div className="space-y-3">
                    {(sub.responses || []).map((resp) => {
                      const statusMeta = REVIEW_STATUS_META[resp.review_status] || {
                        label: resp.review_status,
                        variant: 'neutral',
                      };
                      const isFinalized =
                        resp.review_status === 'APPROVED' ||
                        resp.review_status === 'REJECTED';
                      const linkedReq = resp.requirement_id
                        ? reqById.get(resp.requirement_id)
                        : null;
                      const linkedQuestion = resp.question_id
                        ? questionById.get(resp.question_id)
                        : null;
                      const linkedFormItem = resp.form_item_id
                        ? formItemById.get(resp.form_item_id)
                        : null;
                      const isConfirmingThis =
                        confirming && confirming.responseId === resp.id;

                      return (
                        <div
                          key={resp.id}
                          className="space-y-3 rounded-xl border border-white/[0.06] bg-black/20 p-4"
                        >
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <div className="space-y-1">
                              <p className="text-sm font-medium text-white">
                                {linkedFormItem?.prompt_text ||
                                  linkedQuestion?.question ||
                                  linkedReq?.title ||
                                  'Clarification Item'}
                              </p>
                              <div className="flex flex-wrap items-center gap-2 text-xs">
                                {linkedReq && (
                                  <Badge
                                    variant={
                                      linkedReq.status === 'missing'
                                        ? 'rose'
                                        : linkedReq.status === 'unclear'
                                          ? 'amber'
                                          : 'emerald'
                                    }
                                  >
                                    Requirement: {linkedReq.title}
                                  </Badge>
                                )}
                                {linkedQuestion && (
                                  <Badge variant="indigo">
                                    Linked Question
                                  </Badge>
                                )}
                              </div>
                            </div>
                            <Badge variant={statusMeta.variant}>
                              {statusMeta.label}
                            </Badge>
                          </div>

                          {linkedReq?.sourcePhrase && (
                            <div className="flex items-start gap-2 rounded-lg border border-white/[0.05] bg-white/[0.02] px-3 py-2 text-xs text-slate-400">
                              <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                              <span>
                                Original excerpt: &ldquo;{linkedReq.sourcePhrase}&rdquo;
                              </span>
                            </div>
                          )}

                          <div className="rounded-xl border border-cyan-400/20 bg-cyan-500/[0.05] p-3">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
                              Client Response
                            </p>
                            <p className="mt-1 text-sm text-white">
                              {resp.response_text}
                            </p>
                          </div>

                          {resp.reviewer_notes && (
                            <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3 text-xs text-slate-300">
                              <span className="font-semibold text-slate-200">
                                Reviewer Notes:{' '}
                              </span>
                              {resp.reviewer_notes}
                            </div>
                          )}

                          {isFinalized ? (
                            <div className="flex items-center gap-2 text-xs text-slate-400 pt-1">
                              <Lock className="h-3.5 w-3.5 text-slate-400" />
                              <span>
                                Finalized decision (immutable)
                                {resp.reviewed_at
                                  ? ` on ${new Date(resp.reviewed_at).toLocaleString()}`
                                  : ''}
                              </span>
                            </div>
                          ) : (
                            <div className="space-y-3 pt-1">
                              <Textarea
                                label="Reviewer Notes (Optional)"
                                rows={2}
                                value={notesByResponse[resp.id] || ''}
                                onChange={(e) =>
                                  setNotesByResponse((prev) => ({
                                    ...prev,
                                    [resp.id]: e.target.value,
                                  }))
                                }
                                placeholder="Add rationale or follow-up instructions..."
                              />

                              {isConfirmingThis ? (
                                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 p-3">
                                  <span className="text-xs text-amber-200">
                                    Confirm finalizing this decision as{' '}
                                    <strong>{confirming.action}</strong>? Approved and
                                    rejected decisions cannot be overwritten later.
                                  </span>
                                  <div className="flex items-center gap-2">
                                    <Button
                                      type="button"
                                      variant="secondary"
                                      size="sm"
                                      disabled={submittingId === resp.id}
                                      onClick={() => setConfirming(null)}
                                    >
                                      Cancel
                                    </Button>
                                    <Button
                                      type="button"
                                      variant="primary"
                                      size="sm"
                                      disabled={submittingId === resp.id}
                                      onClick={() =>
                                        handleSubmitDecision(
                                          resp.id,
                                          confirming.action
                                        )
                                      }
                                    >
                                      {submittingId === resp.id
                                        ? 'Saving...'
                                        : `Confirm ${confirming.action}`}
                                    </Button>
                                  </div>
                                </div>
                              ) : (
                                <div className="flex flex-wrap items-center gap-2">
                                  <Button
                                    type="button"
                                    variant="primary"
                                    size="sm"
                                    icon={CheckCircle2}
                                    disabled={submittingId === resp.id}
                                    onClick={() =>
                                      setConfirming({
                                        responseId: resp.id,
                                        action: 'APPROVED',
                                      })
                                    }
                                  >
                                    Approve
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="secondary"
                                    size="sm"
                                    icon={XCircle}
                                    disabled={submittingId === resp.id}
                                    onClick={() =>
                                      setConfirming({
                                        responseId: resp.id,
                                        action: 'REJECTED',
                                      })
                                    }
                                  >
                                    Reject
                                  </Button>
                                  {resp.review_status !== 'NEEDS_CLARIFICATION' && (
                                    <Button
                                      type="button"
                                      variant="secondary"
                                      size="sm"
                                      icon={MessageSquareWarning}
                                      disabled={submittingId === resp.id}
                                      onClick={() =>
                                        handleSubmitDecision(
                                          resp.id,
                                          'REQUESTED_CLARIFICATION'
                                        )
                                      }
                                    >
                                      Request Clarification
                                    </Button>
                                  )}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </GlassCard>

      {/* Immutable Audit History */}
      <GlassCard className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-white">
            <History className="h-4 w-4 text-indigo-400" />
            <h2 className="text-base font-semibold">
              Clarification Audit History
            </h2>
          </div>
          <Badge variant="neutral">{auditLogs.length} events</Badge>
        </div>

        {auditLogs.length === 0 ? (
          <p className="text-xs text-slate-400">
            No review decisions recorded yet.
          </p>
        ) : (
          <div className="space-y-2.5">
            {auditLogs.map((log) => {
              const actionMeta = AUDIT_ACTION_META[log.action] || {
                label: log.action,
                variant: 'neutral',
              };
              return (
                <div
                  key={log.id}
                  className="flex flex-col gap-2 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={actionMeta.variant}>
                        {actionMeta.label}
                      </Badge>
                      <span className="text-xs text-slate-400">
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                      {log.actor_id && (
                        <span className="font-mono text-[11px] text-slate-500">
                          Actor: {String(log.actor_id).slice(0, 8)}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-300">
                      {log.previous_state?.review_status || 'PENDING_REVIEW'} →{' '}
                      {log.new_state?.review_status || log.action}
                      {log.notes ? ` • "${log.notes}"` : ''}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
