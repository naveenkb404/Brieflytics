import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Copy,
  Check,
  Pencil,
  CheckCircle2,
  CheckSquare,
  Square,
  ArrowLeft,
  HelpCircle,
  X,
} from 'lucide-react';
import {
  PageHeader,
  GlassCard,
  Badge,
  Button,
  Input,
  Textarea,
} from '../components/ui';
import { WorkflowStepper } from '../components/workspace/WorkflowStepper';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

const PRIORITY_GROUPS = [
  {
    key: 'High',
    title: 'High Priority',
    subtitle: 'Must be answered before estimating, scheduling, or starting production.',
    badgeVariant: 'rose',
  },
  {
    key: 'Medium',
    title: 'Medium Priority',
    subtitle: 'Required to lock operational ownership, revision limits, and sign-off flow.',
    badgeVariant: 'amber',
  },
  {
    key: 'Low',
    title: 'Low Priority',
    subtitle: 'Helpful for visual direction and future roadmap alignment.',
    badgeVariant: 'cyan',
  },
];

function QuestionCard({
  item,
  selected,
  onToggleSelect,
  onToggleResolved,
  onUpdateQuestion,
}) {
  const [copied, setCopied] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftQuestion, setDraftQuestion] = useState(item.question);
  const [draftWhy, setDraftWhy] = useState(item.why);

  const badgeVariant =
    item.priority === 'High'
      ? 'rose'
      : item.priority === 'Medium'
      ? 'amber'
      : 'cyan';

  const handleCopyOne = async () => {
    try {
      await navigator.clipboard.writeText(item.question);
    } catch {
      // ignore
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleSave = async () => {
    if (!draftQuestion.trim()) return;
    await onUpdateQuestion(item.id, {
      question: draftQuestion.trim(),
      why: draftWhy.trim(),
    });
    setEditing(false);
  };

  const handleCancel = () => {
    setDraftQuestion(item.question);
    setDraftWhy(item.why);
    setEditing(false);
  };

  return (
    <GlassCard
      padding="sm"
      className={`space-y-3 transition-all duration-200 ${
        item.resolved ? 'opacity-70 border-emerald-500/25' : 'hover:border-white/15'
      }`}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex flex-1 items-start gap-3">
          <button
            type="button"
            onClick={() => onToggleSelect(item.id)}
            aria-label={`Select question: ${item.question}`}
            className="mt-0.5 cursor-pointer text-slate-400 hover:text-cyan-300"
          >
            {selected ? (
              <CheckSquare className="h-4 w-4 text-cyan-400" />
            ) : (
              <Square className="h-4 w-4" />
            )}
          </button>

          <div className="flex-1 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={badgeVariant}>{item.priority} Priority</Badge>
              <Badge variant="neutral">{item.relatedRequirement}</Badge>
              {item.resolved && <Badge variant="emerald">Resolved</Badge>}
            </div>

            {editing ? (
              <div className="space-y-3 rounded-xl border border-cyan-400/25 bg-[#060914]/70 p-3.5">
                <Input
                  label="Question"
                  value={draftQuestion}
                  onChange={(e) => setDraftQuestion(e.target.value)}
                />
                <Textarea
                  label="Why Clarification Is Needed"
                  rows={2}
                  value={draftWhy}
                  onChange={(e) => setDraftWhy(e.target.value)}
                />
                <div className="flex justify-end gap-2">
                  <Button variant="ghost" size="sm" icon={X} onClick={handleCancel}>
                    Cancel
                  </Button>
                  <Button variant="primary" size="sm" icon={Check} onClick={handleSave}>
                    Save
                  </Button>
                </div>
              </div>
            ) : (
              <>
                <h3
                  className={`text-sm font-semibold sm:text-base ${
                    item.resolved ? 'text-slate-400 line-through' : 'text-white'
                  }`}
                >
                  {item.question}
                </h3>
                <p className="text-xs leading-relaxed text-slate-400">
                  <strong className="text-slate-300">Why it matters:</strong> {item.why}
                </p>
              </>
            )}
          </div>
        </div>

        {!editing && (
          <div className="flex shrink-0 flex-wrap items-center gap-2 pl-7 sm:pl-0">
            <Button
              variant="secondary"
              size="sm"
              icon={copied ? Check : Copy}
              onClick={handleCopyOne}
            >
              {copied ? 'Copied' : 'Copy'}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              icon={Pencil}
              onClick={() => setEditing(true)}
            >
              Edit
            </Button>
            <Button
              variant={item.resolved ? 'secondary' : 'ghost'}
              size="sm"
              icon={CheckCircle2}
              onClick={() => onToggleResolved(item.id)}
              className={item.resolved ? 'border-emerald-400/35 text-emerald-300' : ''}
            >
              {item.resolved ? 'Resolved' : 'Mark Resolved'}
            </Button>
          </div>
        )}
      </div>
    </GlassCard>
  );
}

export function ClientQuestionsPage() {
  const { activeProject, questions, updateQuestion, toggleQuestionResolved } = useBrief();
  const { showToast } = useToast();
  const [selectedIds, setSelectedIds] = useState([]);
  const [bulkStatus, setBulkStatus] = useState('');

  const resolvedCount = questions.filter((q) => q.resolved).length;

  const toggleSelect = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleUpdate = async (id, updates) => {
    try {
      await updateQuestion(id, updates);
      showToast('Question updated in PostgreSQL.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to update question.', 'warning');
    }
  };

  const handleResolve = async (id) => {
    try {
      await toggleQuestionResolved(id);
      showToast('Question status updated.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to update question status.', 'warning');
    }
  };

  const copyList = async (list, label) => {
    if (list.length === 0) return;
    const text = list
      .map((q, idx) => `${idx + 1}. [${q.priority}] ${q.question}`)
      .join('\n');
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // ignore
    }
    setBulkStatus(label);
    setTimeout(() => setBulkStatus(''), 2200);
  };

  return (
    <div className="space-y-8">
      <WorkflowStepper />

      <PageHeader
        eyebrow={activeProject?.project_name || 'Client Alignment'}
        title="Prioritized Client Questions"
        description="Send these targeted clarification questions to your client to resolve missing and unclear items before finalizing your commitment."
        actions={
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              variant="secondary"
              size="sm"
              icon={Copy}
              disabled={selectedIds.length === 0}
              onClick={() =>
                copyList(
                  questions.filter((q) => selectedIds.includes(q.id)),
                  `Copied ${selectedIds.length} selected!`
                )
              }
            >
              Copy Selected ({selectedIds.length})
            </Button>
            <Button
              variant="primary"
              size="sm"
              icon={bulkStatus ? Check : Copy}
              disabled={questions.length === 0}
              onClick={() => copyList(questions, 'Copied all questions!')}
            >
              {bulkStatus || 'Copy All Questions'}
            </Button>
          </div>
        }
      />

      {questions.length === 0 ? (
        <GlassCard className="space-y-4 py-10 text-center">
          <h2 className="text-lg font-semibold text-white">No Client Questions Generated</h2>
          <p className="text-sm text-slate-400">
            Analyze a project request to automatically generate prioritized clarification questions.
          </p>
          <Link to="/workspace" className="inline-block">
            <Button variant="primary">Create New Brief</Button>
          </Link>
        </GlassCard>
      ) : (
        <>
          <GlassCard padding="sm" className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2.5 text-sm text-slate-300">
              <HelpCircle className="h-4 w-4 text-cyan-400" />
              <span>
                <strong className="text-white">{questions.length}</strong> total questions •{' '}
                <strong className="text-emerald-300">{resolvedCount}</strong> resolved
              </span>
            </div>
            <div className="text-xs text-slate-400">
              Select checkboxes to copy a custom subset for your client email.
            </div>
          </GlassCard>

          <div className="space-y-8">
            {PRIORITY_GROUPS.map((group) => {
              const groupQuestions = questions.filter((q) => q.priority === group.key);
              return (
                <section key={group.key} className="space-y-3">
                  <div className="flex flex-col gap-1 border-b border-white/[0.06] pb-3 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex items-center gap-2.5">
                      <Badge variant={group.badgeVariant}>{group.title}</Badge>
                      <span className="text-xs text-slate-400">
                        ({groupQuestions.length} {groupQuestions.length === 1 ? 'question' : 'questions'})
                      </span>
                    </div>
                    <p className="text-xs text-slate-400">{group.subtitle}</p>
                  </div>

                  {groupQuestions.length > 0 ? (
                    <div className="space-y-3">
                      {groupQuestions.map((item) => (
                        <QuestionCard
                          key={item.id}
                          item={item}
                          selected={selectedIds.includes(item.id)}
                          onToggleSelect={toggleSelect}
                          onToggleResolved={handleResolve}
                          onUpdateQuestion={handleUpdate}
                        />
                      ))}
                    </div>
                  ) : (
                    <GlassCard padding="sm" className="text-xs text-slate-500">
                      No {group.key.toLowerCase()} priority questions in this project.
                    </GlassCard>
                  )}
                </section>
              );
            })}
          </div>
        </>
      )}

      <div className="flex flex-col items-center justify-between gap-4 border-t border-white/[0.08] pt-6 sm:flex-row">
        <Link to="/brief">
          <Button variant="secondary" icon={ArrowLeft}>
            Back to Project Brief
          </Button>
        </Link>
        <Link to="/workspace">
          <Button variant="ghost">Start Another Brief</Button>
        </Link>
      </div>
    </div>
  );
}
