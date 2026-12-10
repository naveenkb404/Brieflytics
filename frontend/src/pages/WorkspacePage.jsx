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
  AlertCircle,
} from 'lucide-react';
import { PageHeader, GlassCard, Input, Textarea, Button, Badge, StatusBadge } from '../components/ui';
import { useBrief, FITNESS_SAMPLE_REQUEST } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

export function WorkspacePage() {
  const navigate = useNavigate();
  const { submitAndAnalyze } = useBrief();
  const { showToast } = useToast();

  const [projectName, setProjectName] = useState('');
  const [rawRequest, setRawRequest] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const charCount = rawRequest.length;
  const isTooShort = rawRequest.trim().length < 20;

  const handleLoadExample = () => {
    setProjectName('Fitness Studio Website');
    setRawRequest(FITNESS_SAMPLE_REQUEST);
    setError('');
  };

  const handleClear = () => {
    setRawRequest('');
    setError('');
  };

  const handleAnalyze = async () => {
    if (isTooShort || isAnalyzing) return;
    setError('');
    setIsAnalyzing(true);
    try {
      const result = await submitAndAnalyze(projectName || 'Client Project Brief', rawRequest);
      showToast('AI analysis completed and saved to your project!', 'success');
      navigate(`/analysis?projectId=${result.project.id}`);
    } catch (err) {
      const msg = err.message || 'AI analysis failed. Please try again.';
      setError(msg);
      showToast(msg, 'warning');
    } finally {
      setIsAnalyzing(false);
    }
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
            <Badge variant="cyan">Step 1 • Client Request Input</Badge>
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
                disabled={!rawRequest || isAnalyzing}
              >
                Clear Input
              </Button>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          <Input
            label="Project Name"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            placeholder="e.g., Fitness Studio Website"
            disabled={isAnalyzing}
          />

          <div className="space-y-2">
            <Textarea
              label="Client Project Request (Minimum 20 characters)"
              rows={10}
              value={rawRequest}
              onChange={(e) => setRawRequest(e.target.value)}
              placeholder="Paste a client email, Slack thread, or meeting summary here..."
              disabled={isAnalyzing}
              className="min-h-[220px] text-sm sm:text-base"
            />
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Saved securely to your authenticated PostgreSQL workspace</span>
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
              disabled={isTooShort || isAnalyzing}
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

        {/* Right Column: Privacy & Data-Use Panel */}
        <div className="lg:col-span-4 space-y-5">
          <GlassCard className="space-y-3 border-cyan-400/20">
            <div className="flex items-center gap-2.5 text-cyan-300">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-400/10">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <h2 className="text-sm font-semibold text-white">Security &amp; Data Isolation</h2>
            </div>
            <p className="text-xs leading-relaxed text-slate-300">
              Your submissions, AI requirement analyses, and generated briefs are stored in PostgreSQL and scoped strictly to your authenticated account.
            </p>
            <div className="space-y-2 border-t border-white/[0.06] pt-3 text-xs text-slate-400">
              <div className="flex items-start gap-2">
                <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                <span>Authenticated via HttpOnly cookies—no tokens stored in localStorage.</span>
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
