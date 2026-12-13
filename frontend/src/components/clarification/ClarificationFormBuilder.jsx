import React, { useState, useMemo } from 'react';
import {
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
  Eye,
  EyeOff,
  Send,
  Save,
  Copy,
  Check,
  Link2,
  Loader2,
  FileText,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';
import { GlassCard, Badge, Button, Input, Textarea } from '../ui';
import { useToast } from '../../context/ToastContext';
import {
  createClarificationForm,
  publishClarificationForm,
} from '../../lib/clarificationApi';

const FIELD_TYPES = [
  { value: 'SHORT_TEXT', label: 'Short Text' },
  { value: 'LONG_TEXT', label: 'Long Text' },
  { value: 'SINGLE_CHOICE', label: 'Single Choice' },
  { value: 'DATE', label: 'Date' },
  { value: 'BUDGET', label: 'Budget' },
];

const FORM_STATUS_BADGE = {
  DRAFT: { label: 'Draft', variant: 'amber' },
  PUBLISHED: { label: 'Published', variant: 'emerald' },
  CLOSED: { label: 'Closed', variant: 'rose' },
};

function suggestFieldType(text, category = '') {
  const lower = `${text} ${category}`.toLowerCase();
  if (/(budget|cost|price|pricing|spend|funding|fee)/.test(lower)) return 'BUDGET';
  if (/(deadline|target date|completion date|due date|launch date|timeline|when)/.test(lower)) {
    return 'DATE';
  }
  if (text.length <= 80 && /^(which |how many|who |name of)/i.test(text)) {
    return 'SHORT_TEXT';
  }
  return 'LONG_TEXT';
}

export function ClarificationFormBuilder({
  projectId,
  briefId,
  questions = [],
  requirements = [],
  forms = [],
  onFormsUpdated,
}) {
  const { showToast } = useToast();

  const unresolvedQuestions = useMemo(
    () => questions.filter((q) => !q.resolved),
    [questions]
  );

  const unresolvedRequirements = useMemo(
    () =>
      requirements.filter(
        (r) => !r.isResolved && (r.status === 'unclear' || r.status === 'missing')
      ),
    [requirements]
  );

  const [title, setTitle] = useState('Project Scope Clarification Form');
  const [description, setDescription] = useState(
    'Please clarify the open scope items below so we can finalize the project brief.'
  );
  const [expiresInDays, setExpiresInDays] = useState(7);
  const [allowMultiple, setAllowMultiple] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [publishingId, setPublishingId] = useState(null);
  const [createdResult, setCreatedResult] = useState(null);
  const [copiedLink, setCopiedLink] = useState(false);

  const [items, setItems] = useState(() =>
    unresolvedQuestions.map((q, idx) => ({
      localId: `q-${q.id}`,
      sourceKey: `question:${q.id}`,
      question_id: q.id,
      requirement_id: null,
      prompt_text: q.question,
      helper_text: q.why || '',
      field_type: suggestFieldType(q.question),
      options_text: 'Option A\nOption B',
      is_required: true,
      display_order: idx,
    }))
  );

  const selectedSourceKeys = useMemo(
    () => new Set(items.map((item) => item.sourceKey).filter(Boolean)),
    [items]
  );

  const toggleQuestionItem = (q) => {
    const key = `question:${q.id}`;
    if (selectedSourceKeys.has(key)) {
      setItems((prev) => prev.filter((item) => item.sourceKey !== key));
      return;
    }
    setItems((prev) => [
      ...prev,
      {
        localId: `q-${q.id}-${Date.now()}`,
        sourceKey: key,
        question_id: q.id,
        requirement_id: null,
        prompt_text: q.question,
        helper_text: q.why || '',
        field_type: suggestFieldType(q.question),
        options_text: 'Option A\nOption B',
        is_required: true,
        display_order: prev.length,
      },
    ]);
  };

  const toggleRequirementItem = (req) => {
    const key = `req:${req.id}`;
    if (selectedSourceKeys.has(key)) {
      setItems((prev) => prev.filter((item) => item.sourceKey !== key));
      return;
    }
    setItems((prev) => [
      ...prev,
      {
        localId: `r-${req.id}-${Date.now()}`,
        sourceKey: key,
        question_id: null,
        requirement_id: req.id,
        prompt_text: `Please clarify: ${req.title}`,
        helper_text: req.explanation || req.description || '',
        field_type: suggestFieldType(req.title, req.category || ''),
        options_text: 'Option A\nOption B',
        is_required: true,
        display_order: prev.length,
      },
    ]);
  };

  const handleAddCustomItem = () => {
    setItems((prev) => [
      ...prev,
      {
        localId: `custom-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        sourceKey: null,
        question_id: null,
        requirement_id: null,
        prompt_text: '',
        helper_text: '',
        field_type: 'LONG_TEXT',
        options_text: 'Option A\nOption B',
        is_required: true,
        display_order: prev.length,
      },
    ]);
  };

  const handleUpdateItem = (localId, patch) => {
    setItems((prev) =>
      prev.map((item) => (item.localId === localId ? { ...item, ...patch } : item))
    );
  };

  const handleRemoveItem = (localId) => {
    setItems((prev) => prev.filter((item) => item.localId !== localId));
  };

  const handleMoveItem = (index, direction) => {
    setItems((prev) => {
      const target = index + direction;
      if (target < 0 || target >= prev.length) return prev;
      const copy = [...prev];
      const [moved] = copy.splice(index, 1);
      copy.splice(target, 0, moved);
      return copy;
    });
  };

  const validateBuilder = () => {
    if (!title.trim() || title.trim().length < 3) {
      showToast('Form title must be at least 3 characters.', 'warning');
      return false;
    }
    if (items.length === 0) {
      showToast('Select or add at least one clarification question.', 'warning');
      return false;
    }
    for (let i = 0; i < items.length; i += 1) {
      const item = items[i];
      if (!item.prompt_text.trim() || item.prompt_text.trim().length < 3) {
        showToast(`Question #${i + 1} must be at least 3 characters.`, 'warning');
        return false;
      }
      if (item.field_type === 'SINGLE_CHOICE') {
        const opts = item.options_text
          .split('\n')
          .map((o) => o.trim())
          .filter(Boolean);
        if (opts.length < 2) {
          showToast(
            `Question #${i + 1} (Single Choice) requires at least 2 options.`,
            'warning'
          );
          return false;
        }
      }
    }
    return true;
  };

  const handleCreateForm = async (publishImmediately) => {
    if (submitting || !validateBuilder()) return;
    setSubmitting(true);
    try {
      const payload = {
        brief_id: briefId || null,
        title: title.trim(),
        description: description.trim() || null,
        allow_multiple_submissions: allowMultiple,
        expires_in_days: Number(expiresInDays) || 7,
        publish_immediately: publishImmediately,
        custom_items: items.map((item, idx) => {
          const parsedOptions =
            item.field_type === 'SINGLE_CHOICE'
              ? item.options_text
                  .split('\n')
                  .map((o) => o.trim())
                  .filter(Boolean)
              : null;
          return {
            question_id: item.question_id || null,
            requirement_id: item.requirement_id || null,
            prompt_text: item.prompt_text.trim(),
            helper_text: item.helper_text.trim() || null,
            field_type: item.field_type,
            options_json: parsedOptions,
            is_required: Boolean(item.is_required),
            display_order: idx,
          };
        }),
      };

      const result = await createClarificationForm(projectId, payload);
      setCreatedResult(result);
      setCopiedLink(false);
      onFormsUpdated?.(result.form);
      showToast(
        publishImmediately
          ? 'Clarification form created and published.'
          : 'Clarification form saved as draft.',
        'success'
      );
    } catch (err) {
      showToast(err.message || 'Failed to create clarification form.', 'warning');
    } finally {
      setSubmitting(false);
    }
  };

  const handlePublishExisting = async (formId) => {
    if (publishingId) return;
    setPublishingId(formId);
    try {
      const updated = await publishClarificationForm(formId);
      onFormsUpdated?.(updated, true);
      showToast('Clarification form is now published and accepting responses.', 'success');
    } catch (err) {
      showToast(err.message || 'Failed to publish clarification form.', 'warning');
    } finally {
      setPublishingId(null);
    }
  };

  const shareUrl = useMemo(() => {
    if (!createdResult?.share_token) return '';
    const origin =
      typeof window !== 'undefined' ? window.location.origin : '';
    return `${origin}/clarify/${createdResult.share_token}`;
  }, [createdResult]);

  const handleCopyShareLink = async () => {
    if (!shareUrl) return;
    try {
      await navigator.clipboard.writeText(shareUrl);
    } catch {
      // Clipboard fallback ignored in non-secure test contexts
    }
    setCopiedLink(true);
    showToast('Public clarification link copied to clipboard.', 'success');
    setTimeout(() => setCopiedLink(false), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Generated Share Link Banner */}
      {createdResult && (
        <GlassCard className="border-emerald-400/30 bg-emerald-500/[0.05] space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-emerald-300">
              <CheckCircle2 className="h-5 w-5" />
              <h3 className="text-sm font-semibold">
                {createdResult.form.status === 'PUBLISHED'
                  ? 'Clarification Form Published'
                  : 'Clarification Form Saved as Draft'}
              </h3>
            </div>
            <Badge
              variant={
                FORM_STATUS_BADGE[createdResult.form.status]?.variant || 'neutral'
              }
            >
              {FORM_STATUS_BADGE[createdResult.form.status]?.label ||
                createdResult.form.status}
            </Badge>
          </div>
          <p className="text-xs text-slate-300">
            {createdResult.form.status === 'PUBLISHED'
              ? 'Share this public link with your client. No BriefReady account is required to submit answers.'
              : 'This link is currently inactive while the form is in Draft. Publish the form below before sharing it with your client.'}
          </p>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <div className="flex-1 truncate rounded-xl border border-white/10 bg-black/30 px-3 py-2 font-mono text-xs text-cyan-300">
              {shareUrl}
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              icon={copiedLink ? Check : Copy}
              onClick={handleCopyShareLink}
            >
              {copiedLink ? 'Copied Link' : 'Copy Share Link'}
            </Button>
          </div>
        </GlassCard>
      )}

      {/* Existing Forms List */}
      <GlassCard className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">
              Project Clarification Forms
            </h2>
          </div>
          <Badge variant="neutral">{forms.length} total</Badge>
        </div>

        {forms.length === 0 ? (
          <p className="text-xs text-slate-400">
            No clarification forms created yet for this project. Use the builder below to generate one.
          </p>
        ) : (
          <div className="space-y-2.5">
            {forms.map((form) => {
              const statusMeta = FORM_STATUS_BADGE[form.status] || {
                label: form.status,
                variant: 'neutral',
              };
              return (
                <div
                  key={form.id}
                  className="flex flex-col gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-medium text-white">
                        {form.title}
                      </span>
                      <Badge variant={statusMeta.variant}>{statusMeta.label}</Badge>
                      <Badge variant="cyan">
                        {form.items?.length || 0} questions
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-400">
                      Created {new Date(form.created_at).toLocaleString()}
                      {form.allow_multiple_submissions
                        ? ' • Multiple submissions allowed'
                        : ' • Single submission'}
                    </p>
                  </div>

                  {form.status === 'DRAFT' && (
                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      disabled={publishingId === form.id}
                      icon={publishingId === form.id ? Loader2 : Send}
                      className={
                        publishingId === form.id
                          ? '[&_svg:first-child]:animate-spin'
                          : ''
                      }
                      onClick={() => handlePublishExisting(form.id)}
                    >
                      {publishingId === form.id ? 'Publishing...' : 'Publish Form'}
                    </Button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </GlassCard>

      {/* Form Metadata + Source Picker + Builder */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Unresolved Backlog Selector */}
        <GlassCard className="space-y-5 lg:col-span-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-white">
                Unresolved Scope Items
              </h3>
            </div>
            <p className="text-xs text-slate-400">
              Select unresolved questions or unclear/missing requirements to include in this form.
            </p>
          </div>

          <div className="space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Client Questions ({unresolvedQuestions.length})
            </p>
            {unresolvedQuestions.length === 0 ? (
              <p className="text-xs text-slate-500">No unresolved questions.</p>
            ) : (
              <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                {unresolvedQuestions.map((q) => {
                  const checked = selectedSourceKeys.has(`question:${q.id}`);
                  return (
                    <label
                      key={q.id}
                      className={`flex cursor-pointer items-start gap-2.5 rounded-xl border p-2.5 text-xs transition ${
                        checked
                          ? 'border-cyan-400/40 bg-cyan-500/10 text-white'
                          : 'border-white/[0.06] bg-white/[0.02] text-slate-300 hover:bg-white/[0.04]'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleQuestionItem(q)}
                        className="mt-0.5 rounded border-white/20 bg-transparent text-cyan-400 focus:ring-cyan-400/40"
                      />
                      <span className="leading-snug">{q.question}</span>
                    </label>
                  );
                })}
              </div>
            )}
          </div>

          <div className="space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Unclear &amp; Missing Requirements ({unresolvedRequirements.length})
            </p>
            {unresolvedRequirements.length === 0 ? (
              <p className="text-xs text-slate-500">
                No unresolved requirements found.
              </p>
            ) : (
              <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                {unresolvedRequirements.map((req) => {
                  const checked = selectedSourceKeys.has(`req:${req.id}`);
                  return (
                    <label
                      key={req.id}
                      className={`flex cursor-pointer items-start gap-2.5 rounded-xl border p-2.5 text-xs transition ${
                        checked
                          ? 'border-cyan-400/40 bg-cyan-500/10 text-white'
                          : 'border-white/[0.06] bg-white/[0.02] text-slate-300 hover:bg-white/[0.04]'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleRequirementItem(req)}
                        className="mt-0.5 rounded border-white/20 bg-transparent text-cyan-400 focus:ring-cyan-400/40"
                      />
                      <div className="space-y-1">
                        <span className="block font-medium leading-snug">
                          {req.title}
                        </span>
                        <Badge
                          variant={req.status === 'missing' ? 'rose' : 'amber'}
                        >
                          {req.status === 'missing' ? 'Missing' : 'Unclear'}
                        </Badge>
                      </div>
                    </label>
                  );
                })}
              </div>
            )}
          </div>
        </GlassCard>

        {/* Right: Form Editor & Live Preview */}
        <GlassCard className="space-y-5 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] pb-4">
            <div>
              <h2 className="text-base font-semibold text-white">
                Clarification Form Builder
              </h2>
              <p className="text-xs text-slate-400">
                Customize prompts, field types, order, and required rules before sharing.
              </p>
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              icon={showPreview ? EyeOff : Eye}
              onClick={() => setShowPreview((p) => !p)}
            >
              {showPreview ? 'Edit Builder' : 'Live Preview'}
            </Button>
          </div>

          {showPreview ? (
            <div className="space-y-4 rounded-2xl border border-cyan-400/20 bg-white/[0.02] p-5">
              <div className="space-y-1 border-b border-white/[0.06] pb-3">
                <Badge variant="cyan">Client Preview</Badge>
                <h3 className="text-lg font-semibold text-white">{title}</h3>
                {description && (
                  <p className="text-sm text-slate-300">{description}</p>
                )}
              </div>
              <div className="space-y-4">
                {items.map((item, idx) => (
                  <div
                    key={item.localId}
                    className="space-y-1.5 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3.5"
                  >
                    <p className="text-sm font-medium text-white">
                      {idx + 1}. {item.prompt_text || 'Untitled question'}
                      {item.is_required && (
                        <span className="ml-1 text-rose-400">*</span>
                      )}
                    </p>
                    {item.helper_text && (
                      <p className="text-xs text-slate-400">{item.helper_text}</p>
                    )}
                    {item.field_type === 'SINGLE_CHOICE' ? (
                      <div className="space-y-1 pt-1">
                        {item.options_text
                          .split('\n')
                          .map((o) => o.trim())
                          .filter(Boolean)
                          .map((opt) => (
                            <div
                              key={opt}
                              className="flex items-center gap-2 text-xs text-slate-300"
                            >
                              <span className="h-3 w-3 rounded-full border border-white/30" />
                              <span>{opt}</span>
                            </div>
                          ))}
                      </div>
                    ) : (
                      <div className="mt-1 rounded-lg border border-white/10 bg-black/20 px-3 py-2 text-xs text-slate-500">
                        {item.field_type} input
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Form Title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Project Scope Clarification Form"
                />
                <Input
                  label="Link Expiry (Days)"
                  type="number"
                  min={1}
                  max={90}
                  value={expiresInDays}
                  onChange={(e) => setExpiresInDays(e.target.value)}
                />
              </div>

              <Textarea
                label="Client Instructions / Description"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Explain what the client should clarify..."
              />

              <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={allowMultiple}
                  onChange={(e) => setAllowMultiple(e.target.checked)}
                  className="rounded border-white/20 bg-transparent text-cyan-400 focus:ring-cyan-400/40"
                />
                <span>Allow multiple client submissions on this link</span>
              </label>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                    Form Questions ({items.length})
                  </span>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    icon={Plus}
                    onClick={handleAddCustomItem}
                  >
                    Add Custom Question
                  </Button>
                </div>

                {items.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-white/15 p-6 text-center text-xs text-slate-400">
                    Select unresolved items from the left panel or click &ldquo;Add Custom Question&rdquo;.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {items.map((item, idx) => (
                      <div
                        key={item.localId}
                        className="space-y-3 rounded-xl border border-white/[0.08] bg-white/[0.02] p-4"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-cyan-300">
                            Question #{idx + 1}
                          </span>
                          <div className="flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => handleMoveItem(idx, -1)}
                              disabled={idx === 0}
                              aria-label={`Move question ${idx + 1} up`}
                              className="rounded-lg p-1.5 text-slate-400 hover:bg-white/[0.06] hover:text-white disabled:opacity-30"
                            >
                              <ArrowUp className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => handleMoveItem(idx, 1)}
                              disabled={idx === items.length - 1}
                              aria-label={`Move question ${idx + 1} down`}
                              className="rounded-lg p-1.5 text-slate-400 hover:bg-white/[0.06] hover:text-white disabled:opacity-30"
                            >
                              <ArrowDown className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => handleRemoveItem(item.localId)}
                              aria-label={`Remove question ${idx + 1}`}
                              className="rounded-lg p-1.5 text-rose-400 hover:bg-rose-500/10"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </div>

                        <div className="grid gap-3 sm:grid-cols-3">
                          <div className="sm:col-span-2">
                            <Input
                              label="Question Prompt"
                              value={item.prompt_text}
                              onChange={(e) =>
                                handleUpdateItem(item.localId, {
                                  prompt_text: e.target.value,
                                })
                              }
                              placeholder="Enter question for the client..."
                            />
                          </div>
                          <div className="space-y-1.5">
                            <label className="block text-xs font-medium uppercase tracking-wider text-slate-300">
                              Field Type
                            </label>
                            <select
                              value={item.field_type}
                              onChange={(e) =>
                                handleUpdateItem(item.localId, {
                                  field_type: e.target.value,
                                })
                              }
                              className="w-full rounded-xl border border-white/10 bg-[#0b1225] px-3 py-2.5 text-sm text-slate-100 focus:border-cyan-400/60 focus:outline-none"
                            >
                              {FIELD_TYPES.map((ft) => (
                                <option key={ft.value} value={ft.value}>
                                  {ft.label}
                                </option>
                              ))}
                            </select>
                          </div>
                        </div>

                        <Input
                          label="Helper Text (Optional)"
                          value={item.helper_text}
                          onChange={(e) =>
                            handleUpdateItem(item.localId, {
                              helper_text: e.target.value,
                            })
                          }
                          placeholder="Context or formatting guidance..."
                        />

                        {item.field_type === 'SINGLE_CHOICE' && (
                          <Textarea
                            label="Choice Options (one per line, min 2)"
                            rows={3}
                            value={item.options_text}
                            onChange={(e) =>
                              handleUpdateItem(item.localId, {
                                options_text: e.target.value,
                              })
                            }
                          />
                        )}

                        <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                          <input
                            type="checkbox"
                            checked={item.is_required}
                            onChange={(e) =>
                              handleUpdateItem(item.localId, {
                                is_required: e.target.checked,
                              })
                            }
                            className="rounded border-white/20 bg-transparent text-cyan-400 focus:ring-cyan-400/40"
                          />
                          <span>Required field</span>
                        </label>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap justify-end gap-3 border-t border-white/[0.06] pt-4">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={submitting}
                  icon={Save}
                  onClick={() => handleCreateForm(false)}
                >
                  Save as Draft
                </Button>
                <Button
                  type="button"
                  variant="primary"
                  disabled={submitting}
                  icon={submitting ? Loader2 : Link2}
                  className={submitting ? '[&_svg:first-child]:animate-spin' : ''}
                  onClick={() => handleCreateForm(true)}
                >
                  {submitting ? 'Creating Form...' : 'Publish & Generate Link'}
                </Button>
              </div>
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
