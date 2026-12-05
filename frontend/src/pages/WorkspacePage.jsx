import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  FileText,
  Eraser,
  ShieldCheck,
  Loader2,
  ArrowRight,
  Lock,
} from 'lucide-react';
import { PageHeader, GlassCard, Textarea, Button, Badge, StatusBadge } from '../components/ui';
import { useBrief, FITNESS_SAMPLE_REQUEST } from '../context/BriefContext';

export function WorkspacePage() {
  const navigate = useNavigate();
  const { requestText, setRequestText, runAnalysis } = useBrief();
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const charCount = requestText.length;
  const isEmpty = requestText.trim().length === 0;

  const handleLoadExample = () => {
    setRequestText(FITNESS_SAMPLE_REQUEST);
  };

  const handleClear = () => {
    setRequestText('');
  };

  const handleAnalyze = () => {
    if (isEmpty || isAnalyzing) return;
    setIsAnalyzing(true);
    setTimeout(() => {
      runAnalysis(requestText);
      setIsAnalyzing(false);
      navigate('/analysis');
    }, 950);
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="BriefReady Workspace"
        title="Create Your Project Brief"
        description="Paste an unstructured client email, chat message, or discovery note below. BriefReady extracts confirmed scope, flags unclear phrases, and surfaces missing decisions before you commit."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Main Submission Card */}
        <GlassCard className="lg:col-span-8 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Badge variant="cyan">Step 1 • Client Request Input</Badge>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                icon={FileText}
                onClick={handleLoadExample}
                disabled={isAnalyzing}
              >
                Example Request
              </Button>
              <Button
                variant="ghost"
                size="sm"
                icon={Eraser}
                onClick={handleClear}
                disabled={isEmpty || isAnalyzing}
              >
                Clear Input
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <Textarea
              label="Client Project Request"
              rows={10}
              value={requestText}
              onChange={(e) => setRequestText(e.target.value)}
              placeholder="Paste a client email, Slack thread, or meeting summary here..."
              disabled={isAnalyzing}
              className="min-h-[230px] text-sm sm:text-base"
            />
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Supports emails, chat transcripts, and raw project notes</span>
              <span className="font-medium tabular-nums text-slate-300">
                {charCount.toLocaleString()} {charCount === 1 ? 'character' : 'characters'}
              </span>
            </div>
          </div>

          <div className="flex flex-col gap-3 border-t border-white/[0.06] pt-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
              <span>Classifies into:</span>
              <StatusBadge status="confirmed" showIcon={false} />
              <StatusBadge status="unclear" showIcon={false} />
              <StatusBadge status="missing" showIcon={false} />
            </div>

            <Button
              variant="primary"
              size="lg"
              onClick={handleAnalyze}
              disabled={isEmpty || isAnalyzing}
              icon={isAnalyzing ? Loader2 : Sparkles}
              rightIcon={!isAnalyzing ? ArrowRight : undefined}
              className={`group sm:min-w-[210px] ${
                isAnalyzing ? '[&_svg:first-child]:animate-spin' : ''
              }`}
            >
              {isAnalyzing ? 'Analyzing Request...' : 'Analyze Request'}
            </Button>
          </div>
        </GlassCard>

        {/* Right Column: Privacy & Data-Use Panel + What Happens Next */}
        <div className="lg:col-span-4 space-y-5">
          <GlassCard className="space-y-3 border-cyan-400/20">
            <div className="flex items-center gap-2.5 text-cyan-300">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-400/10">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <h2 className="text-sm font-semibold text-white">Privacy &amp; Data Use</h2>
            </div>
            <p className="text-xs leading-relaxed text-slate-300">
              Your pasted client requests remain inside your browser session (<code className="text-cyan-300">localStorage</code>) for this frontend demonstration.
            </p>
            <div className="space-y-2 border-t border-white/[0.06] pt-3 text-xs text-slate-400">
              <div className="flex items-start gap-2">
                <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                <span>No data is sent to external servers or third-party AI APIs.</span>
              </div>
              <div className="flex items-start gap-2">
                <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                <span>Missing requirements are never fabricated as confirmed facts.</span>
              </div>
            </div>
          </GlassCard>

          <GlassCard className="space-y-3">
            <h2 className="text-sm font-semibold text-white">What BriefReady Checks</h2>
            <ul className="space-y-2.5 text-xs text-slate-400">
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                <span>
                  <strong className="text-slate-200">Confirmed:</strong> Explicit deliverables, pages, and assets backed by source quotes.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                <span>
                  <strong className="text-slate-200">Unclear:</strong> Subjective phrases like &ldquo;modern&rdquo; or &ldquo;as quickly as possible&rdquo;.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-rose-400" />
                <span>
                  <strong className="text-slate-200">Missing:</strong> Unstated deadlines, budget, hosting, revisions, and approval rules.
                </span>
              </li>
            </ul>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
