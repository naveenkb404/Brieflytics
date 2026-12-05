import React, { useState } from 'react';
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
  const { briefDoc, setBriefDoc, deliverables, setDeliverables } = useBrief();
  const [draftDoc, setDraftDoc] = useState(briefDoc);
  const [savedNotice, setSavedNotice] = useState(false);
  const [copiedNotice, setCopiedNotice] = useState(false);

  // Deliverables checklist state
  const [newItemLabel, setNewItemLabel] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editingLabel, setEditingLabel] = useState('');

  const completedCount = deliverables.filter((d) => d.done).length;
  const completionPct =
    deliverables.length > 0 ? Math.round((completedCount / deliverables.length) * 100) : 0;

  const handleFieldChange = (key, value) => {
    setDraftDoc((prev) => ({ ...prev, [key]: value }));
    setSavedNotice(false);
  };

  const handleSaveChanges = () => {
    setBriefDoc(draftDoc);
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 2500);
  };

  const handleCopyBrief = async () => {
    const formatted = BRIEF_SECTIONS.map(
      (sec) => `## ${sec.title}\n${draftDoc[sec.key] || ''}`
    ).join('\n\n');

    try {
      await navigator.clipboard.writeText(formatted);
      setCopiedNotice(true);
      setTimeout(() => setCopiedNotice(false), 2500);
    } catch {
      setCopiedNotice(true);
      setTimeout(() => setCopiedNotice(false), 2500);
    }
  };

  const handleDownloadPdf = () => {
    window.print();
  };

  // Deliverables handlers
  const toggleDeliverable = (id) => {
    setDeliverables((prev) =>
      prev.map((d) => (d.id === id ? { ...d, done: !d.done } : d))
    );
  };

  const handleAddDeliverable = (e) => {
    e.preventDefault();
    if (!newItemLabel.trim()) return;
    const text = newItemLabel.trim();
    setDeliverables((prev) => [
      ...prev,
      {
        id: `del-${Date.now()}`,
        label: text,
        done: false,
        unresolved: /to be confirmed/i.test(text),
      },
    ]);
    setNewItemLabel('');
  };

  const startEditItem = (item) => {
    setEditingId(item.id);
    setEditingLabel(item.label);
  };

  const saveEditItem = (id) => {
    if (!editingLabel.trim()) return;
    const text = editingLabel.trim();
    setDeliverables((prev) =>
      prev.map((d) =>
        d.id === id
          ? { ...d, label: text, unresolved: /to be confirmed/i.test(text) }
          : d
      )
    );
    setEditingId(null);
    setEditingLabel('');
  };

  const removeDeliverable = (id) => {
    setDeliverables((prev) => prev.filter((d) => d.id !== id));
  };

  return (
    <div className="space-y-8">
      <WorkflowStepper />

      <PageHeader
        eyebrow="Structured Output"
        title="Project Brief & Deliverables"
        description="Edit any section below. Confirmed requirements are locked as established scope, while unconfirmed items remain clearly marked To be confirmed."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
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
              onClick={handleDownloadPdf}
            >
              Download as PDF
            </Button>
            <Button
              variant="primary"
              size="sm"
              icon={savedNotice ? Check : Save}
              onClick={handleSaveChanges}
            >
              {savedNotice ? 'Saved' : 'Save Changes'}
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

        {/* Progress Bar */}
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/[0.06]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-cyan-400 to-indigo-500 transition-all duration-500 ease-out"
            style={{ width: `${completionPct}%` }}
          />
        </div>

        {/* Checklist Items */}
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
                    <span
                      className={
                        item.done ? 'text-slate-400 line-through' : 'text-slate-100'
                      }
                    >
                      {item.label}
                    </span>
                    {item.unresolved && (
                      <StatusBadge status="unclear" showIcon={false} className="ml-1 text-[10px]" />
                    )}
                  </button>

                  <div className="no-print flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => startEditItem(item)}
                      aria-label="Edit checklist item"
                      className="cursor-pointer rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-white/[0.06] hover:text-white"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => removeDeliverable(item.id)}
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

        {/* Add Item Form */}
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

      {/* Connected Workflow Footer Navigation */}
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
          >
            {savedNotice ? 'Changes Saved' : 'Save Changes'}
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
