import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Save,
  Copy,
  Check,
  Download,
  ArrowRight,
  ArrowLeft,
  CheckSquare,
  Square,
  Pencil,
  Trash2,
  Plus,
  History,
  ShieldCheck,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  Textarea,
  Input,
  Button,
  Badge,
  StatusBadge,
} from '../components/ui';
import { WorkflowStepper } from '../components/workspace/WorkflowStepper';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';
import {
  listApprovedClarifications,
  listProjectScopeVersions,
} from '../lib/clarificationApi';

const BRIEF_SECTIONS = [
  { key: 'projectOverview', title: 'Project Overview', badge: 'Confirmed', variant: 'emerald' },
  { key: 'projectObjectives', title: 'Project Objectives', badge: 'Confirmed', variant: 'emerald' },
  { key: 'confirmedDeliverables', title: 'Confirmed Deliverables', badge: 'Confirmed', variant: 'emerald' },
  { key: 'featuresAndRequirements', title: 'Features and Requirements', badge: 'Confirmed', variant: 'emerald' },
  { key: 'contentResponsibilities', title: 'Content Responsibilities', badge: 'Partial • To be confirmed', variant: 'amber' },
  { key: 'technicalConstraints', title: 'Technical Constraints', badge: 'Partial • To be confirmed', variant: 'amber' },
  { key: 'timeline', title: 'Timeline', badge: 'To be confirmed', variant: 'amber' },
  { key: 'scopeBoundaries', title: 'Scope Boundaries', badge: 'Protected', variant: 'cyan' },
  { key: 'definitionOfDone', title: 'Definition of Done', badge: 'Partial • To be confirmed', variant: 'amber' },
  { key: 'unresolvedDecisions', title: 'Unresolved Decisions', badge: 'Missing / To be confirmed', variant: 'rose' },
];

export function ProjectBriefPage() {
  const {
    activeProject,
    briefDoc,
    deliverables,
    saveBrief,
    addDeliverable,
    toggleDeliverable,
    editDeliverable,
    deleteDeliverable,
  } = useBrief();
  const { showToast } = useToast();

  const [draftDoc, setDraftDoc] = useState(briefDoc);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [copiedNotice, setCopiedNotice] = useState(false);

  const [newItemLabel, setNewItemLabel] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editingLabel, setEditingLabel] = useState('');
  const [appliedClarifications, setAppliedClarifications] = useState([]);
  const [latestScopeVersion, setLatestScopeVersion] = useState(null);

  useEffect(() => {
    setDraftDoc(briefDoc);
  }, [briefDoc]);

  useEffect(() => {
    if (!activeProject?.id) return;
    let active = true;
    Promise.all([
      listApprovedClarifications(activeProject.id, 'APPLIED').catch(() => []),
      listProjectScopeVersions(activeProject.id).catch(() => []),
    ]).then(([applied, versions]) => {
      if (!active) return;
      setAppliedClarifications(Array.isArray(applied) ? applied : []);
      if (Array.isArray(versions) && versions.length > 0) {
        const sorted = [...versions].sort(
          (a, b) => b.version_number - a.version_number
        );
        setLatestScopeVersion(sorted[0]);
      } else {
        setLatestScopeVersion(null);
      }
    });
    return () => {
      active = false;
    };
  }, [activeProject?.id, briefDoc]);

  const completedCount = deliverables.filter((d) => d.done).length;
  const completionPct =
    deliverables.length > 0 ? Math.round((completedCount / deliverables.length) * 100) : 0;

  if (!briefDoc?.id) {
    return (
      <div className="space-y-8">
        <WorkflowStepper />
        <GlassCard className="space-y-4 py-10 text-center">
          <h2 className="text-lg font-semibold text-white">No Project Brief Generated Yet</h2>
          <p className="text-sm text-slate-400">
            Analyze a client request first or open a saved project from your repository.
          </p>
          <div className="flex justify-center gap-3">
            <Link to="/workspace">
              <Button variant="primary">Create New Brief</Button>
            </Link>
            <Link to="/workspace/briefs">
              <Button variant="secondary">Saved Briefs</Button>
            </Link>
          </div>
        </GlassCard>
      </div>
    );
  }

  const handleFieldChange = (key, value) => {
    setDraftDoc((prev) => ({ ...prev, [key]: value }));
    setSavedNotice(false);
  };

  const handleSaveChanges = async () => {
    if (saving) return;
    setSaving(true);
    try {
      await saveBrief(draftDoc);
      setSavedNotice(true);
      showToast('Project brief saved to PostgreSQL.', 'success');
      setTimeout(() => setSavedNotice(false), 2500);
    } catch (err) {
      showToast(err.message || 'Failed to save brief.', 'warning');
    } finally {
      setSaving(false);
    }
  };

  const handleCopyBrief = async () => {
    const formatted = BRIEF_SECTIONS.map(
      (sec) => `## ${sec.title}\n${draftDoc[sec.key] || ''}`
    ).join('\n\n');

    try {
      await navigator.clipboard.writeText(formatted);
    } catch {
      // ignore
    }
    setCopiedNotice(true);
    showToast('Project brief copied to clipboard.', 'success');
    setTimeout(() => setCopiedNotice(false), 2500);
  };

  const handleAddDeliverable = async (e) => {
    e.preventDefault();
    if (!newItemLabel.trim()) return;
    try {
      await addDeliverable(newItemLabel.trim());
      setNewItemLabel('');
      showToast('Deliverable added.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to add deliverable.', 'warning');
    }
  };

  const saveEditItem = async (id) => {
    if (!editingLabel.trim()) return;
    try {
      await editDeliverable(id, editingLabel.trim());
      setEditingId(null);
      setEditingLabel('');
      showToast('Deliverable updated.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to update deliverable.', 'warning');
    }
  };

  return (
    <div className="space-y-8">
      <WorkflowStepper />

      <PageHeader
        eyebrow={activeProject?.project_name || 'Structured Output'}
        title="Project Brief & Deliverables"
        description="Edit any section below. Confirmed requirements are locked as established scope, while unconfirmed items remain clearly marked To be confirmed."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
            {latestScopeVersion && (
              <Badge variant="indigo" icon={History}>
                Scope v{latestScopeVersion.version_number}.0
              </Badge>
            )}
            <Button
              variant="secondary"
              size="sm"
              icon={copiedNotice ? Check : Copy}
              onClick={handleCopyBrief}
            >
              {copiedNotice ? 'Copied Brief' : 'Copy Brief'}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              icon={Download}
              onClick={() => window.print()}
            >
              Download as PDF
            </Button>
            <Button
              variant="primary"
              size="sm"
              icon={savedNotice ? Check : Save}
              onClick={handleSaveChanges}
              disabled={saving}
            >
              {saving ? 'Saving...' : savedNotice ? 'Saved' : 'Save Changes'}
            </Button>
          </div>
        }
      />

      {/* Deliverables Checklist Card */}
      <GlassCard className="space-y-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-semibold text-white">Deliverables Checklist</h2>
              <Badge variant="cyan">{completionPct}% Complete</Badge>
            </div>
            <p className="text-xs text-slate-400">
              Derived from confirmed requirements. Unresolved items are marked &ldquo;To be confirmed&rdquo;.
            </p>
          </div>
          <span className="text-xs font-medium text-slate-300">
            {completedCount} of {deliverables.length} completed
          </span>
        </div>

        <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/[0.06]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-cyan-400 to-indigo-500 transition-all duration-500 ease-out"
            style={{ width: `${completionPct}%` }}
          />
        </div>

        <div className="space-y-2">
          {deliverables.map((item) => (
            <div
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.06] bg-white/[0.025] px-3.5 py-2.5 transition-colors hover:border-white/15"
            >
              {editingId === item.id ? (
                <div className="flex flex-1 items-center gap-2">
                  <Input
                    value={editingLabel}
                    onChange={(e) => setEditingLabel(e.target.value)}
                    className="py-1.5 text-sm"
                  />
                  <Button
                    variant="primary"
                    size="sm"
                    icon={Check}
                    onClick={() => saveEditItem(item.id)}
                  >
                    Save
                  </Button>
                </div>
              ) : (
                <>
                  <button
                    type="button"
                    onClick={() => toggleDeliverable(item.id)}
                    className="flex flex-1 cursor-pointer items-center gap-3 text-left text-sm"
                  >
                    {item.done ? (
                      <CheckSquare className="h-4 w-4 shrink-0 text-emerald-400" />
                    ) : (
                      <Square className="h-4 w-4 shrink-0 text-slate-500" />
                    )}
                    <span className={item.done ? 'text-slate-400 line-through' : 'text-slate-100'}>
                      {item.label}
                    </span>
                    {item.unresolved && (
                      <StatusBadge status="unclear" showIcon={false} className="ml-1 text-[10px]" />
                    )}
                  </button>

                  <div className="no-print flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(item.id);
                        setEditingLabel(item.label);
                      }}
                      aria-label="Edit checklist item"
                      className="cursor-pointer rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-white/[0.06] hover:text-white"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteDeliverable(item.id)}
                      aria-label="Delete checklist item"
                      className="cursor-pointer rounded-lg p-1.5 text-slate-500 transition-colors hover:bg-rose-500/10 hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleAddDeliverable} className="no-print flex gap-2 pt-1">
          <Input
            placeholder="Add deliverable (append '— To be confirmed' if unresolved)..."
            value={newItemLabel}
            onChange={(e) => setNewItemLabel(e.target.value)}
          />
          <Button type="submit" variant="secondary" icon={Plus} className="shrink-0">
            Add Item
          </Button>
        </form>
      </GlassCard>

      {/* Applied Clarifications & Supplementary Evidence */}
      {appliedClarifications.length > 0 && (
        <GlassCard className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <h2 className="text-base font-semibold text-white">
                Approved &amp; Applied Client Clarifications
              </h2>
            </div>
            <Badge variant="emerald">
              {appliedClarifications.length} applied
            </Badge>
          </div>

          {appliedClarifications.some(
            (c) => c.target_section !== 'approved_clarifications_only'
          ) && (
            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Brief Scope Updates
              </p>
              {appliedClarifications
                .filter(
                  (c) => c.target_section !== 'approved_clarifications_only'
                )
                .map((c) => (
                  <div
                    key={c.id}
                    className="space-y-1.5 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3.5"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="indigo">
                        Section: {String(c.target_section || 'scope').replace(/_/g, ' ')}
                      </Badge>
                      {c.is_scope_change && (
                        <Badge variant="rose">Scope Change</Badge>
                      )}
                      {c.audit_metadata?.original_title && (
                        <span className="text-xs text-slate-400">
                          {c.audit_metadata.original_title}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-white">{c.approved_text}</p>
                  </div>
                ))}
            </div>
          )}

          {appliedClarifications.some(
            (c) => c.target_section === 'approved_clarifications_only'
          ) && (
            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Supplementary Clarifications (Recorded Evidence Only)
              </p>
              {appliedClarifications
                .filter(
                  (c) => c.target_section === 'approved_clarifications_only'
                )
                .map((c) => (
                  <div
                    key={c.id}
                    className="space-y-1.5 rounded-xl border border-cyan-400/20 bg-cyan-500/[0.04] p-3.5"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="cyan">Supplementary Evidence</Badge>
                      {c.audit_metadata?.original_title && (
                        <span className="text-xs text-slate-400">
                          {c.audit_metadata.original_title}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-white">{c.approved_text}</p>
                  </div>
                ))}
            </div>
          )}
        </GlassCard>
      )}

      {/* 10 Editable Structured Brief Sections */}
      <div className="grid gap-5 md:grid-cols-2">
        {BRIEF_SECTIONS.map((section) => (
          <GlassCard key={section.key} className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-base font-semibold text-white">{section.title}</h3>
              <Badge variant={section.variant}>{section.badge}</Badge>
            </div>
            <Textarea
              rows={4}
              value={draftDoc[section.key] || ''}
              onChange={(e) => handleFieldChange(section.key, e.target.value)}
              className="text-xs leading-relaxed sm:text-sm"
            />
          </GlassCard>
        ))}
      </div>

      <div className="no-print flex flex-col items-center justify-between gap-4 border-t border-white/[0.08] pt-6 sm:flex-row">
        <Link to="/analysis">
          <Button variant="secondary" icon={ArrowLeft}>
            Back to Analysis
          </Button>
        </Link>
        <div className="flex items-center gap-3">
          <Button
            variant="secondary"
            icon={savedNotice ? Check : Save}
            onClick={handleSaveChanges}
            disabled={saving}
          >
            {saving ? 'Saving...' : savedNotice ? 'Changes Saved' : 'Save Changes'}
          </Button>
          <Link to="/questions">
            <Button variant="primary" size="lg" rightIcon={ArrowRight} className="group">
              Continue to Client Questions
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
