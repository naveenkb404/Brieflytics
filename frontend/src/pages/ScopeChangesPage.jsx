import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldAlert,
  GitCompare,
  PlusCircle,
  Edit3,
  AlertOctagon,
  Copy,
  Check,
  Sparkles,
  Loader2,
} from 'lucide-react';
import { PageHeader, GlassCard, Badge, Textarea, Button } from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';
import { apiFetch } from '../lib/api';

export function ScopeChangesPage() {
  const { activeProject, briefDoc } = useBrief();
  const { showToast } = useToast();

  const [newRequest, setNewRequest] = useState('');
  const [changeResult, setChangeResult] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [copiedReply, setCopiedReply] = useState(false);

  React.useEffect(() => {
    setChangeResult(null);
    setNewRequest('');
  }, [activeProject?.id]);

  if (!activeProject?.id) {
    return (
      <GlassCard className="space-y-4 py-10 text-center">
        <h2 className="text-lg font-semibold text-white">No Active Project Selected</h2>
        <p className="text-sm text-slate-400">
          Open or create a project brief first to compare incoming scope changes.
        </p>
        <Link to="/workspace" className="inline-block">
          <Button variant="primary">Create New Brief</Button>
        </Link>
      </GlassCard>
    );
  }

  const handleAnalyzeChange = async () => {
    if (newRequest.trim().length < 10) {
      showToast('Enter at least 10 characters to compare against the agreed scope.', 'warning');
      return;
    }
    setAnalyzing(true);
    try {
      const res = await apiFetch(
        `/api/v1/projects/${activeProject.id}/scope-changes/analyze`,
        {
          method: 'POST',
          body: { new_request: newRequest.trim() },
        }
      );
      setChangeResult(res);
      showToast('Scope change comparison completed.', 'success');
    } catch (err) {
      showToast(err.message || 'Scope comparison failed.', 'warning');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleCopyReply = async () => {
    if (!changeResult?.suggested_client_response) return;
    try {
      await navigator.clipboard.writeText(changeResult.suggested_client_response);
    } catch {
      // ignore
    }
    setCopiedReply(true);
    showToast('Suggested client response copied to clipboard.', 'success');
    setTimeout(() => setCopiedReply(false), 2000);
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={activeProject.project_name}
        title="Scope Change Comparison"
        description="Compare incoming client requests against your PostgreSQL agreed scope baseline to spot added, modified, and potentially out-of-scope work."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-emerald-300">
              <GitCompare className="h-4 w-4" />
              <h2 className="text-base font-semibold text-white">Original Agreed Scope</h2>
            </div>
            <Badge variant="emerald">Baseline</Badge>
          </div>
          <div className="whitespace-pre-line rounded-xl border border-white/[0.06] bg-[#060914]/65 p-4 text-xs leading-relaxed text-slate-300 sm:text-sm">
            {briefDoc.confirmedDeliverables || 'No deliverables baseline generated yet.'}
          </div>
          <p className="text-xs text-slate-400">
            Scope boundaries: {briefDoc.scopeBoundaries || 'To be confirmed'}
          </p>
        </GlassCard>

        <GlassCard className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-amber-300">
              <ShieldAlert className="h-4 w-4" />
              <h2 className="text-base font-semibold text-white">New Client Request</h2>
            </div>
            <Badge variant="amber">Incoming Change</Badge>
          </div>

          <Textarea
            rows={5}
            value={newRequest}
            onChange={(e) => setNewRequest(e.target.value)}
            placeholder="Paste a new follow-up email or Slack message from the client (e.g., adding Stripe checkout or a booking calendar)..."
          />

          <Button
            variant="primary"
            onClick={handleAnalyzeChange}
            disabled={analyzing || newRequest.trim().length < 10}
            icon={analyzing ? Loader2 : Sparkles}
            className={`w-full ${analyzing ? '[&_svg:first-child]:animate-spin' : ''}`}
          >
            {analyzing ? 'Comparing Against Baseline...' : 'Compare Scope Change'}
          </Button>
        </GlassCard>
      </div>

      {changeResult && (
        <>
          <GlassCard padding="sm" className="flex flex-col gap-2 border-cyan-400/25 bg-cyan-500/[0.05] sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-0.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                Advisory Notice (Baseline v{changeResult.baseline_version})
              </p>
              <p className="text-sm text-slate-200">{changeResult.contractual_notice}</p>
            </div>
            <Badge variant="rose" className="shrink-0">Scope Impact: To be confirmed</Badge>
          </GlassCard>

          <div className="grid gap-6 md:grid-cols-3">
            <GlassCard className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold text-white">
                  <PlusCircle className="h-4 w-4 text-cyan-400" />
                  New Requirements
                </span>
                <Badge variant="cyan">{changeResult.new_requirements.length}</Badge>
              </div>
              <ul className="space-y-2 text-xs text-slate-300">
                {changeResult.new_requirements.map((item, idx) => (
                  <li key={idx} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 space-y-1">
                    <p className="font-medium text-white">{item.requirement}</p>
                    <p className="text-slate-400">{item.explanation}</p>
                  </li>
                ))}
              </ul>
            </GlassCard>

            <GlassCard className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold text-white">
                  <Edit3 className="h-4 w-4 text-amber-400" />
                  Modified Requirements
                </span>
                <Badge variant="amber">{changeResult.modified_requirements.length}</Badge>
              </div>
              <ul className="space-y-2 text-xs text-slate-300">
                {changeResult.modified_requirements.map((item, idx) => (
                  <li key={idx} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5 space-y-1">
                    <p className="font-medium text-white">{item.requirement}</p>
                    <p className="text-slate-400">{item.explanation}</p>
                  </li>
                ))}
              </ul>
            </GlassCard>

            <GlassCard className="space-y-3 border-rose-500/25">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold text-white">
                  <AlertOctagon className="h-4 w-4 text-rose-400" />
                  Potentially Out-of-Scope
                </span>
                <Badge variant="rose">{changeResult.potentially_out_of_scope.length}</Badge>
              </div>
              <div className="space-y-2">
                {changeResult.potentially_out_of_scope.map((entry, idx) => (
                  <div key={idx} className="space-y-1 rounded-lg border border-rose-500/20 bg-rose-500/[0.06] p-2.5">
                    <p className="text-xs font-semibold text-rose-200">{entry.requirement}</p>
                    <p className="text-[11px] text-slate-300">{entry.explanation}</p>
                  </div>
                ))}
              </div>
            </GlassCard>
          </div>

          <GlassCard className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-white">Suggested Response to Client</h2>
                <p className="text-xs text-slate-400">
                  Polite clarification clarifying scope boundaries without committing to unconfirmed dates or pricing.
                </p>
              </div>
              <Button variant="secondary" size="sm" icon={copiedReply ? Check : Copy} onClick={handleCopyReply}>
                {copiedReply ? 'Copied Reply' : 'Copy Response'}
              </Button>
            </div>
            <Textarea
              rows={6}
              value={changeResult.suggested_client_response}
              onChange={(e) =>
                setChangeResult((prev) => ({ ...prev, suggested_client_response: e.target.value }))
              }
              className="text-xs leading-relaxed sm:text-sm"
            />
          </GlassCard>
        </>
      )}
    </div>
  );
}
