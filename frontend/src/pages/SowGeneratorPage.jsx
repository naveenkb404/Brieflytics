import React, { useState, useEffect } from 'react';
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
import {
  PageHeader,
  GlassCard,
  Badge,
  Textarea,
  Button,
} from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

const SOW_SECTIONS = [
  { key: 'projectOverview', title: 'Project Overview' },
  { key: 'objectives', title: 'Objectives' },
  { key: 'scopeOfWork', title: 'Scope of Work' },
  { key: 'deliverables', title: 'Deliverables' },
  { key: 'responsibilities', title: 'Responsibilities' },
  { key: 'timeline', title: 'Timeline' },
  { key: 'exclusions', title: 'Exclusions' },
  { key: 'acceptanceCriteria', title: 'Acceptance Criteria' },
  { key: 'pendingDecisions', title: 'Pending Decisions' },
];

function createSowFromBrief(briefDoc) {
  return {
    projectOverview: briefDoc.projectOverview,
    objectives: briefDoc.projectObjectives,
    scopeOfWork: `${briefDoc.featuresAndRequirements}\n\n${briefDoc.technicalConstraints}`,
    deliverables: briefDoc.confirmedDeliverables,
    responsibilities: briefDoc.contentResponsibilities,
    timeline: briefDoc.timeline,
    exclusions: briefDoc.scopeBoundaries,
    acceptanceCriteria: briefDoc.definitionOfDone,
    pendingDecisions: briefDoc.unresolvedDecisions,
  };
}

export function SowGeneratorPage() {
  const { briefDoc } = useBrief();
  const { showToast } = useToast();

  const [sowDoc, setSowDoc] = useState(() => {
    try {
      const saved = localStorage.getItem('briefready_sow_draft');
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore
    }
    return createSowFromBrief(briefDoc);
  });
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    try {
      localStorage.setItem('briefready_sow_draft', JSON.stringify(sowDoc));
    } catch {
      // ignore
    }
  }, [sowDoc]);

  const handleGenerateDraft = () => {
    setGenerating(true);
    setTimeout(() => {
      setSowDoc(createSowFromBrief(briefDoc));
      setGenerating(false);
      showToast('Statement of Work draft regenerated from your Project Brief.', 'success');
    }, 850);
  };

  const formatSowText = () =>
    [
      'STATEMENT OF WORK (DRAFT — REQUIRES HUMAN REVIEW)',
      '====================================================',
      '',
      ...SOW_SECTIONS.map((sec) => `## ${sec.title}\n${sowDoc[sec.key] || ''}\n`),
      'NOTICE: This draft requires human review and is not legal advice or an automatically binding contract.',
    ].join('\n');

  const handleCopy = async () => {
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
        eyebrow="Statement of Work"
        title="Editable SoW Draft Generator"
        description="Generate a structured Statement of Work draft directly from your confirmed project brief, with all unresolved decisions clearly separated."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
            <Button
              variant="secondary"
              size="sm"
              icon={copied ? Check : Copy}
              onClick={handleCopy}
            >
              {copied ? 'Copied' : 'Copy Content'}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              icon={Download}
              onClick={handleDownloadTxt}
            >
              Download .TXT
            </Button>
            <Button
              variant="secondary"
              size="sm"
              icon={Printer}
              onClick={() => window.print()}
            >
              Print / PDF
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleGenerateDraft}
              disabled={generating}
              icon={generating ? Loader2 : Sparkles}
              className={generating ? '[&_svg:first-child]:animate-spin' : ''}
            >
              {generating ? 'Generating...' : 'Generate Draft'}
            </Button>
          </div>
        }
      />

      {/* Legal Disclaimer Banner */}
      <GlassCard
        padding="sm"
        className="flex items-start gap-3 border-amber-400/30 bg-amber-500/[0.06]"
      >
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <p className="text-xs leading-relaxed text-amber-100 sm:text-sm">
          <strong>Important Notice:</strong> Generated Statement of Work drafts require human review and do not constitute legal advice or an automatically binding contract. Verify all &ldquo;To be confirmed&rdquo; items before formal execution.
        </p>
      </GlassCard>

      {/* Editable SoW Sections */}
      <div className="grid gap-5 md:grid-cols-2">
        {SOW_SECTIONS.map((sec, idx) => (
          <GlassCard
            key={sec.key}
            className={`space-y-3 ${sec.key === 'pendingDecisions' ? 'md:col-span-2 border-rose-500/25' : ''}`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <FileSignature className="h-4 w-4 text-cyan-400" />
                <h2 className="text-base font-semibold text-white">
                  {idx + 1}. {sec.title}
                </h2>
              </div>
              {sec.key === 'pendingDecisions' && (
                <Badge variant="rose">To be confirmed</Badge>
              )}
            </div>
            <Textarea
              rows={sec.key === 'pendingDecisions' ? 5 : 4}
              value={sowDoc[sec.key] || ''}
              onChange={(e) =>
                setSowDoc((prev) => ({ ...prev, [sec.key]: e.target.value }))
              }
              className="text-xs leading-relaxed sm:text-sm"
            />
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
