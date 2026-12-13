import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  FileSignature,
  Sparkles,
  Copy,
  Check,
  Download,
  ShieldAlert,
  Loader2,
  Printer,
} from 'lucide-react';
import { PageHeader, GlassCard, Badge, Textarea, Button } from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';
import { apiFetch } from '../lib/api';

const SOW_SECTIONS = [
  { key: 'project_overview', title: 'Project Overview' },
  { key: 'objectives', title: 'Objectives' },
  { key: 'scope_of_work', title: 'Scope of Work' },
  { key: 'deliverables', title: 'Deliverables' },
  { key: 'responsibilities', title: 'Responsibilities' },
  { key: 'timeline', title: 'Timeline' },
  { key: 'exclusions', title: 'Exclusions' },
  { key: 'acceptance_criteria', title: 'Acceptance Criteria' },
  { key: 'pending_decisions', title: 'Pending Decisions' },
];

export function SowGeneratorPage() {
  const { activeProject } = useBrief();
  const { showToast } = useToast();

  const [sowDoc, setSowDoc] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);

  const generateFromBackend = async () => {
    if (!activeProject?.id) return;
    setGenerating(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/sow/generate`, {
        method: 'POST',
      });
      setSowDoc(res);
      showToast('Statement of Work draft generated from PostgreSQL brief.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to generate SoW draft.', 'warning');
    } finally {
      setGenerating(false);
    }
  };

  useEffect(() => {
    setSowDoc(null);
    if (activeProject?.id) {
      generateFromBackend();
    }
  }, [activeProject?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!activeProject?.id) {
    return (
      <GlassCard className="space-y-4 py-10 text-center">
        <h2 className="text-lg font-semibold text-white">No Active Project Selected</h2>
        <p className="text-sm text-slate-400">
          Analyze a project request first to generate an editable Statement of Work draft.
        </p>
        <Link to="/workspace" className="inline-block">
          <Button variant="primary">Create New Brief</Button>
        </Link>
      </GlassCard>
    );
  }

  const formatSowText = () =>
    [
      'STATEMENT OF WORK (DRAFT — REQUIRES HUMAN REVIEW)',
      '====================================================',
      '',
      ...SOW_SECTIONS.map((sec) => `## ${sec.title}\n${sowDoc?.[sec.key] || ''}\n`),
      'NOTICE: This draft requires human review and is not legal advice or an automatically binding contract.',
    ].join('\n');

  const handleCopy = async () => {
    if (!sowDoc) return;
    try {
      await navigator.clipboard.writeText(formatSowText());
    } catch {
      // ignore
    }
    setCopied(true);
    showToast('SoW draft copied to clipboard.', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadTxt = () => {
    if (!sowDoc) return;
    const blob = new Blob([formatSowText()], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'BriefReady-Statement-of-Work-Draft.txt';
    a.click();
    URL.revokeObjectURL(url);
    showToast('SoW draft downloaded as .txt file.', 'success');
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={activeProject.project_name}
        title="Editable SoW Draft Generator"
        description="Generate a structured Statement of Work draft directly from your PostgreSQL project brief, with all unresolved decisions clearly separated."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
            <Button variant="secondary" size="sm" icon={copied ? Check : Copy} onClick={handleCopy} disabled={!sowDoc}>
              {copied ? 'Copied' : 'Copy Content'}
            </Button>
            <Button variant="secondary" size="sm" icon={Download} onClick={handleDownloadTxt} disabled={!sowDoc}>
              Download .TXT
            </Button>
            <Button variant="secondary" size="sm" icon={Printer} onClick={() => window.print()} disabled={!sowDoc}>
              Print / PDF
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={generateFromBackend}
              disabled={generating}
              icon={generating ? Loader2 : Sparkles}
              className={generating ? '[&_svg:first-child]:animate-spin' : ''}
            >
              {generating ? 'Generating...' : 'Regenerate Draft'}
            </Button>
          </div>
        }
      />

      <GlassCard padding="sm" className="flex items-start gap-3 border-amber-400/30 bg-amber-500/[0.06]">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <p className="text-xs leading-relaxed text-amber-100 sm:text-sm">
          <strong>Important Notice:</strong> Generated Statement of Work drafts require human review and do not constitute legal advice or an automatically binding contract. Verify all &ldquo;To be confirmed&rdquo; items before formal execution.
        </p>
      </GlassCard>

      {!sowDoc ? (
        <GlassCard className="flex items-center gap-3 text-sm text-slate-300">
          <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
          <span>Generating Statement of Work draft...</span>
        </GlassCard>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {SOW_SECTIONS.map((sec, idx) => (
            <GlassCard
              key={sec.key}
              className={`space-y-3 ${sec.key === 'pending_decisions' ? 'md:col-span-2 border-rose-500/25' : ''}`}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FileSignature className="h-4 w-4 text-cyan-400" />
                  <h2 className="text-base font-semibold text-white">
                    {idx + 1}. {sec.title}
                  </h2>
                </div>
                {sec.key === 'pending_decisions' && <Badge variant="rose">To be confirmed</Badge>}
              </div>
              <Textarea
                rows={sec.key === 'pending_decisions' ? 5 : 4}
                value={sowDoc[sec.key] || ''}
                onChange={(e) => setSowDoc((prev) => ({ ...prev, [sec.key]: e.target.value }))}
                className="text-xs leading-relaxed sm:text-sm"
              />
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
