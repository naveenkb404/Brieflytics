import React from 'react';
import {
  GitCommitHorizontal,
  Quote,
  ArrowRight,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react';
import { GlassCard, Badge } from '../ui';

export function ClarificationTraceabilityPanel({
  traceability = [],
  loading = false,
  error = '',
}) {
  if (loading) {
    return (
      <GlassCard className="flex items-center justify-center gap-2 py-10 text-sm text-slate-300">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
        <span>Loading clarification traceability...</span>
      </GlassCard>
    );
  }

  return (
    <GlassCard className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <GitCommitHorizontal className="h-4 w-4 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">
              End-to-End Clarification Traceability
            </h2>
          </div>
          <p className="text-xs text-slate-400">
            Tracks each developer-approved clarification from the original request excerpt to its resulting Scope Version without overwriting original evidence.
          </p>
        </div>
        <Badge variant="neutral">{traceability.length} records</Badge>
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

      {traceability.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-400">
          No approved clarifications recorded yet. Only developer-approved responses appear in scope traceability.
        </p>
      ) : (
        <div className="space-y-4">
          {traceability.map((item) => {
            const approved = item.approved_clarification;
            const isApplied = approved.application_status === 'APPLIED';
            const isSupplementary =
              approved.target_section === 'approved_clarifications_only';

            return (
              <div
                key={approved.id}
                className="space-y-3 rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4"
              >
                {/* Status Chain Header */}
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <Badge variant="neutral">Original Request</Badge>
                  <ArrowRight className="h-3 w-3 text-slate-500" />
                  <Badge
                    variant={
                      item.requirement_classification === 'MISSING'
                        ? 'rose'
                        : item.requirement_classification === 'UNCLEAR'
                          ? 'amber'
                          : 'indigo'
                    }
                  >
                    {item.requirement_title || item.question_text || 'Clarification Item'}
                  </Badge>
                  <ArrowRight className="h-3 w-3 text-slate-500" />
                  <Badge variant="emerald" icon={ShieldCheck}>
                    Developer Approved
                  </Badge>
                  <ArrowRight className="h-3 w-3 text-slate-500" />
                  {isApplied ? (
                    <>
                      <Badge
                        variant={
                          approved.is_scope_change
                            ? 'rose'
                            : isSupplementary
                              ? 'indigo'
                              : 'cyan'
                        }
                      >
                        {approved.is_scope_change
                          ? 'Applied Scope Change'
                          : isSupplementary
                            ? 'Supplementary Clarification'
                            : `Updated ${String(approved.target_section || 'scope').replace(/_/g, ' ')}`}
                      </Badge>
                      {item.scope_version_number && (
                        <>
                          <ArrowRight className="h-3 w-3 text-slate-500" />
                          <Badge variant="emerald" icon={CheckCircle2}>
                            Scope v{item.scope_version_number}.0
                          </Badge>
                        </>
                      )}
                    </>
                  ) : (
                    <Badge variant="amber">Awaiting Scope Application</Badge>
                  )}
                </div>

                {/* Detailed Evidence & Decision Grid */}
                <div className="grid gap-3 md:grid-cols-3">
                  <div className="space-y-1 rounded-xl border border-white/[0.06] bg-black/20 p-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      1. Original Evidence
                    </p>
                    {item.original_source_excerpt ? (
                      <p className="flex items-start gap-1.5 text-xs italic text-slate-300">
                        <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                        <span>&ldquo;{item.original_source_excerpt}&rdquo;</span>
                      </p>
                    ) : (
                      <p className="text-xs text-slate-500">
                        No original excerpt (missing requirement or custom question).
                      </p>
                    )}
                    {item.requirement_classification && (
                      <p className="text-[11px] text-slate-500">
                        Preserved classification: {item.requirement_classification}
                      </p>
                    )}
                  </div>

                  <div className="space-y-1 rounded-xl border border-emerald-400/20 bg-emerald-500/[0.04] p-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                      2. Approved Clarification
                    </p>
                    <p className="text-xs text-white">{approved.approved_text}</p>
                    <p className="text-[11px] text-slate-400">
                      Approved {new Date(approved.approved_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="space-y-1 rounded-xl border border-indigo-400/20 bg-indigo-500/[0.04] p-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                      3. Scope Outcome
                    </p>
                    {isApplied ? (
                      <>
                        <p className="text-xs text-slate-200">
                          {isSupplementary
                            ? 'Recorded as supplementary evidence without modifying brief text.'
                            : `Applied to ${String(approved.target_section || 'scope').replace(/_/g, ' ')}`}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {item.scope_version_number
                            ? `Scope Version v${item.scope_version_number}.0`
                            : 'Applied'}
                          {approved.applied_at
                            ? ` • ${new Date(approved.applied_at).toLocaleString()}`
                            : ''}
                        </p>
                      </>
                    ) : (
                      <p className="text-xs text-amber-300">
                        Pending developer application to project scope.
                      </p>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </GlassCard>
  );
}
