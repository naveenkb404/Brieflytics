import React, { useMemo, useState } from 'react';
import {
  History,
  Lock,
  ChevronDown,
  ChevronUp,
  Loader2,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react';
import { GlassCard, Badge } from '../ui';

export function ScopeVersionHistoryPanel({
  versions = [],
  loading = false,
  error = '',
}) {
  const [expandedId, setExpandedId] = useState(null);

  const sortedVersions = useMemo(
    () =>
      [...versions].sort((a, b) => b.version_number - a.version_number),
    [versions]
  );

  const latestVersionNumber =
    sortedVersions.length > 0 ? sortedVersions[0].version_number : null;

  if (loading) {
    return (
      <GlassCard className="flex items-center justify-center gap-2 py-10 text-sm text-slate-300">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
        <span>Loading scope version history...</span>
      </GlassCard>
    );
  }

  return (
    <GlassCard className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-indigo-400" />
            <h2 className="text-base font-semibold text-white">
              Immutable Scope Version History
            </h2>
          </div>
          <p className="text-xs text-slate-400">
            Every approved clarification application and alignment sign-off appends a read-only version snapshot. Historical versions cannot be edited or deleted.
          </p>
        </div>
        <Badge variant="neutral">{sortedVersions.length} versions</Badge>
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

      {sortedVersions.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-400">
          No scope versions recorded yet.
        </p>
      ) : (
        <div className="space-y-3">
          {sortedVersions.map((ver) => {
            const isCurrent = ver.version_number === latestVersionNumber;
            const snapshot = ver.version_snapshot || {};
            const isExpanded = expandedId === ver.id;
            const prevVerNum = snapshot.previous_version_number;
            const prevVerId = ver.previous_version_id || snapshot.previous_version_id;
            const clarificationIds = snapshot.approved_clarification_ids || (
              snapshot.applied_clarification_id
                ? [snapshot.applied_clarification_id]
                : []
            );

            return (
              <div
                key={ver.id}
                className={`rounded-2xl border p-4 transition ${
                  isCurrent
                    ? 'border-cyan-400/35 bg-cyan-500/[0.04]'
                    : 'border-white/[0.07] bg-white/[0.02]'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={isCurrent ? 'cyan' : 'indigo'}>
                        v{ver.version_number}.0
                      </Badge>
                      {isCurrent ? (
                        <Badge variant="emerald" icon={CheckCircle2}>
                          Current Scope Version
                        </Badge>
                      ) : (
                        <Badge variant="neutral" icon={Lock}>
                          Historical (Read-Only)
                        </Badge>
                      )}
                      {snapshot.is_scope_change && (
                        <Badge variant="rose">Scope Change</Badge>
                      )}
                      {snapshot.source && (
                        <Badge variant="neutral">
                          {String(snapshot.source).replace(/_/g, ' ')}
                        </Badge>
                      )}
                    </div>

                    <p className="text-xs text-slate-400">
                      Created {new Date(ver.created_at).toLocaleString()}
                      {ver.created_by_id
                        ? ` • Developer ${String(ver.created_by_id).slice(0, 8)}`
                        : ' • System / Alignment'}
                      {prevVerId
                        ? ` • Previous: ${
                            prevVerNum ? `v${prevVerNum}.0` : String(prevVerId).slice(0, 8)
                          }`
                        : ' • Baseline'}
                    </p>

                    {snapshot.notes && (
                      <p className="text-xs text-slate-300">
                        Notes: {snapshot.notes}
                      </p>
                    )}

                    {clarificationIds.length > 0 && (
                      <p className="text-[11px] text-slate-400">
                        Linked approved clarifications: {clarificationIds.length}
                      </p>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() =>
                      setExpandedId((prev) => (prev === ver.id ? null : ver.id))
                    }
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
                  >
                    <span>{isExpanded ? 'Hide Snapshot' : 'View Snapshot'}</span>
                    {isExpanded ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>

                {isExpanded && (
                  <div className="mt-4 space-y-3 border-t border-white/[0.06] pt-3">
                    {snapshot.brief_snapshot ? (
                      <div className="grid gap-2.5 sm:grid-cols-2">
                        {Object.entries(snapshot.brief_snapshot)
                          .filter(([, val]) => Boolean(val))
                          .map(([key, val]) => (
                            <div
                              key={key}
                              className="rounded-xl border border-white/[0.06] bg-black/20 p-3"
                            >
                              <p className="text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
                                {key.replace(/_/g, ' ')}
                              </p>
                              <p className="mt-1 whitespace-pre-line text-xs text-slate-300">
                                {String(val)}
                              </p>
                            </div>
                          ))}
                      </div>
                    ) : (
                      <div className="rounded-xl border border-white/[0.06] bg-black/20 p-3">
                        <pre className="overflow-x-auto text-xs text-slate-300">
                          {JSON.stringify(snapshot, null, 2)}
                        </pre>
                      </div>
                    )}

                    {Array.isArray(snapshot.checklist_snapshot) &&
                      snapshot.checklist_snapshot.length > 0 && (
                        <div className="rounded-xl border border-white/[0.06] bg-black/20 p-3">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                            Deliverables Snapshot ({snapshot.checklist_snapshot.length})
                          </p>
                          <ul className="mt-1.5 space-y-1 text-xs text-slate-300">
                            {snapshot.checklist_snapshot.map((c) => (
                              <li key={c.id || c.title}>
                                • {c.title}{' '}
                                <span className="text-slate-500">
                                  ({c.is_confirmed ? 'Confirmed' : 'Unconfirmed'}
                                  {c.is_completed ? ', Completed' : ''})
                                </span>
                              </li>
                            ))}
                          </ul>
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
  );
}
