import React, { useState } from 'react';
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
import {
  PageHeader,
  GlassCard,
  Badge,
  Textarea,
  Button,
} from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

const DEFAULT_NEW_REQUEST =
  'Hey! Quick update—can we also add an interactive class-booking calendar where members can reserve spots and pay via Stripe? Also, could we update the Membership Plans page to include a dynamic annual vs. monthly toggle, and add a studio blog?';

const DEFAULT_CHANGE_ANALYSIS = {
  added: [
    'Interactive class-booking calendar for member spot reservations',
    'Stripe payment checkout integration for class/membership billing',
    'Studio blog section with article publishing',
  ],
  modified: [
    'Membership Plans page: updated from static tier display to dynamic annual/monthly pricing toggle',
  ],
  outOfScope: [
    {
      item: 'Stripe payment & member reservation backend',
      reason: 'Requires payment gateway setup, webhook handling, and user booking state not in the original informational website scope.',
    },
    {
      item: 'Studio blog CMS & editorial templates',
      reason: 'Introduces ongoing content management and additional page templates beyond the 4 confirmed pages.',
    },
  ],
  suggestedResponse: `Thanks for sharing these ideas! We reviewed them against the current Fitness Studio Website brief:

• Dynamic annual/monthly toggle on Membership Plans: We can include this as a minor modification to the existing Membership Plans page.
• Class-booking calendar, Stripe payments, and Studio Blog: These are net-new functional additions outside the original brochure-site scope.

Before we proceed, would you like us to quote these additions as Phase 2 (keeping the initial launch fast) or prepare a revised Phase 1 estimate? Timeline and budget impact are To be confirmed once we align on priority.`,
  summary:
    '1 minor page modification + 3 new functional additions detected (2 flagged as potentially out-of-scope). Timeline and budget impact: To be confirmed.',
};

export function ScopeChangesPage() {
  const { briefDoc } = useBrief();
  const { showToast } = useToast();

  const [newRequest, setNewRequest] = useState(DEFAULT_NEW_REQUEST);
  const [changeResult, setChangeResult] = useState(DEFAULT_CHANGE_ANALYSIS);
  const [analyzing, setAnalyzing] = useState(false);
  const [copiedReply, setCopiedReply] = useState(false);

  const handleAnalyzeChange = () => {
    if (!newRequest.trim()) {
      showToast('Enter a new client request to compare against the agreed scope.', 'warning');
      return;
    }
    setAnalyzing(true);
    setTimeout(() => {
      setChangeResult(DEFAULT_CHANGE_ANALYSIS);
      setAnalyzing(false);
      showToast('Scope change comparison updated.', 'success');
    }, 750);
  };

  const handleCopyReply = async () => {
    try {
      await navigator.clipboard.writeText(changeResult.suggestedResponse);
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
        eyebrow="Scope Creep Guardian"
        title="Scope Change Comparison"
        description="Compare incoming client requests against the original agreed scope to spot added, modified, and potentially out-of-scope work."
      />

      {/* Side-by-Side Comparison */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-emerald-300">
              <GitCompare className="h-4 w-4" />
              <h2 className="text-base font-semibold text-white">Original Agreed Scope</h2>
            </div>
            <Badge variant="emerald">Baseline</Badge>
          </div>
          <div className="rounded-xl border border-white/[0.06] bg-[#060914]/65 p-4 text-xs leading-relaxed text-slate-300 whitespace-pre-line sm:text-sm">
            {briefDoc.confirmedDeliverables}
          </div>
          <p className="text-xs text-slate-400">
            Scope boundaries: {briefDoc.scopeBoundaries}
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
            placeholder="Paste a new follow-up email or Slack message from the client..."
          />

          <Button
            variant="primary"
            onClick={handleAnalyzeChange}
            disabled={analyzing}
            icon={analyzing ? Loader2 : Sparkles}
            className={`w-full ${analyzing ? '[&_svg:first-child]:animate-spin' : ''}`}
          >
            {analyzing ? 'Comparing Against Baseline...' : 'Compare Scope Change'}
          </Button>
        </GlassCard>
      </div>

      {/* Change Request Summary */}
      <GlassCard padding="sm" className="flex flex-col gap-2 border-cyan-400/25 bg-cyan-500/[0.05] sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-0.5">
          <p className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
            Change Request Summary
          </p>
          <p className="text-sm text-slate-200">{changeResult.summary}</p>
        </div>
        <Badge variant="rose" className="shrink-0">
          Scope Impact: To be confirmed
        </Badge>
      </GlassCard>

      {/* Added / Modified / Out-of-Scope Breakdown */}
      <div className="grid gap-6 md:grid-cols-3">
        <GlassCard className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-sm font-semibold text-white">
              <PlusCircle className="h-4 w-4 text-cyan-400" />
              Added Requirements
            </span>
            <Badge variant="cyan">{changeResult.added.length}</Badge>
          </div>
          <ul className="space-y-2 text-xs text-slate-300">
            {changeResult.added.map((item) => (
              <li key={item} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                {item}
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
            <Badge variant="amber">{changeResult.modified.length}</Badge>
          </div>
          <ul className="space-y-2 text-xs text-slate-300">
            {changeResult.modified.map((item) => (
              <li key={item} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-2.5">
                {item}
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
            <Badge variant="rose">{changeResult.outOfScope.length}</Badge>
          </div>
          <div className="space-y-2">
            {changeResult.outOfScope.map((entry) => (
              <div
                key={entry.item}
                className="rounded-lg border border-rose-500/20 bg-rose-500/[0.06] p-2.5 space-y-1"
              >
                <p className="text-xs font-semibold text-rose-200">{entry.item}</p>
                <p className="text-[11px] text-slate-300">{entry.reason}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Suggested Client Response */}
      <GlassCard className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-white">
              Suggested Response to Client
            </h2>
            <p className="text-xs text-slate-400">
              Polite, transparent response clarifying scope boundaries without committing to unconfirmed dates or pricing.
            </p>
          </div>
          <Button
            variant="secondary"
            size="sm"
            icon={copiedReply ? Check : Copy}
            onClick={handleCopyReply}
          >
            {copiedReply ? 'Copied Reply' : 'Copy Response'}
          </Button>
        </div>

        <Textarea
          rows={6}
          value={changeResult.suggestedResponse}
          onChange={(e) =>
            setChangeResult((prev) => ({ ...prev, suggestedResponse: e.target.value }))
          }
          className="text-xs leading-relaxed sm:text-sm"
        />
      </GlassCard>
    </div>
  );
}
