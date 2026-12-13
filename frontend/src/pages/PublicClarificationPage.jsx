import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  CheckCircle2,
  AlertTriangle,
  Clock,
  ShieldAlert,
  Loader2,
  Send,
  Calendar,
  DollarSign,
} from 'lucide-react';
import {
  Logo,
  GlassCard,
  Badge,
  Button,
  Input,
  Textarea,
  ThemeToggle,
} from '../components/ui';
import {
  getPublicClarificationForm,
  submitPublicClarificationForm,
} from '../lib/clarificationApi';

function describeLoadError(err) {
  if (!err) return { title: 'Unable to Load Form', detail: 'Please try again later.' };
  if (err.status === 404) {
    return {
      title: 'Clarification Link Not Found',
      detail: 'This clarification link is invalid or no longer exists.',
    };
  }
  if (err.status === 410) {
    return {
      title: 'Clarification Link Expired',
      detail: 'This clarification link has expired. Please request a new link from your project team.',
    };
  }
  if (err.status === 403) {
    return {
      title: 'Clarification Form Unavailable',
      detail:
        err.message ||
        'This clarification form has been revoked, closed, or has not been published yet.',
    };
  }
  return {
    title: 'Unable to Load Clarification Form',
    detail: err.message || 'An unexpected error occurred while loading this form.',
  };
}

export function PublicClarificationPage() {
  const { token } = useParams();
  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [respondentName, setRespondentName] = useState('');
  const [respondentEmail, setRespondentEmail] = useState('');
  const [answers, setAnswers] = useState({});
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submittedResult, setSubmittedResult] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    getPublicClarificationForm(token || '')
      .then((data) => {
        if (!active) return;
        setForm(data);
      })
      .catch((err) => {
        if (!active) return;
        setLoadError(describeLoadError(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const handleAnswerChange = (itemId, value) => {
    setAnswers((prev) => ({ ...prev, [itemId]: value }));
    if (fieldErrors[itemId]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[itemId];
        return next;
      });
    }
    if (submitError) setSubmitError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form || submitting) return;

    const nextErrors = {};
    const preparedAnswers = [];

    for (const item of form.items || []) {
      const val = (answers[item.id] || '').trim();
      if (item.is_required && !val) {
        nextErrors[item.id] = 'This field is required.';
      } else if (val) {
        preparedAnswers.push({
          form_item_id: item.id,
          response_text: val,
        });
      }
    }

    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      setSubmitError('Please complete all required fields before submitting.');
      return;
    }

    if (preparedAnswers.length === 0) {
      setSubmitError('Please provide at least one answer before submitting.');
      return;
    }

    setSubmitting(true);
    setSubmitError('');
    try {
      const result = await submitPublicClarificationForm(token || '', {
        respondent_name: respondentName.trim() || null,
        respondent_email: respondentEmail.trim() || null,
        answers: preparedAnswers,
      });
      setSubmittedResult(result);
    } catch (err) {
      if (err.status === 409) {
        setSubmitError(
          err.message ||
            'A response has already been submitted for this clarification link.'
        );
      } else {
        setSubmitError(err.message || 'Failed to submit clarification responses.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#060a17] text-slate-100">
      <header className="border-b border-white/[0.06] bg-[#060a17]/90 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-4xl items-center justify-between px-4 sm:px-6">
          <Link to="/" aria-label="BriefReady Home">
            <Logo showTagline size="sm" />
          </Link>
          <div className="flex items-center gap-3">
            <Badge variant="cyan">Client Clarification Portal</Badge>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        {loading ? (
          <GlassCard className="flex flex-col items-center justify-center gap-3 py-14 text-center">
            <Loader2 className="h-7 w-7 animate-spin text-cyan-400" />
            <p className="text-sm text-slate-300">Loading clarification form...</p>
          </GlassCard>
        ) : loadError ? (
          <GlassCard className="space-y-4 border-rose-400/25 py-10 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-rose-500/10 text-rose-400">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h1 className="text-lg font-semibold text-white">{loadError.title}</h1>
            <p className="mx-auto max-w-md text-sm text-slate-300">{loadError.detail}</p>
          </GlassCard>
        ) : submittedResult ? (
          <GlassCard className="space-y-5 border-emerald-400/30 bg-emerald-500/[0.04] py-10 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-400">
              <CheckCircle2 className="h-7 w-7" />
            </div>
            <div className="space-y-2">
              <h1 className="text-xl font-semibold text-white">
                Clarification Responses Submitted
              </h1>
              <p className="mx-auto max-w-lg text-sm text-slate-300">
                Thank you. Your {submittedResult.answer_count} response
                {submittedResult.answer_count === 1 ? '' : 's'} have been submitted for
                developer review and do not automatically change the agreed project scope.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2 pt-1">
              <Badge variant="emerald">Status: Pending Review</Badge>
              <Badge variant="neutral">
                Submitted {new Date(submittedResult.submitted_at).toLocaleString()}
              </Badge>
            </div>
          </GlassCard>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="space-y-6">
            {/* Form Header */}
            <GlassCard className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant="indigo">{form.project_name}</Badge>
                {form.expires_at && (
                  <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
                    <Clock className="h-3.5 w-3.5" />
                    Expires {new Date(form.expires_at).toLocaleDateString()}
                  </span>
                )}
              </div>
              <h1 className="text-2xl font-bold tracking-tight text-white">
                {form.title}
              </h1>
              {form.description && (
                <p className="text-sm leading-relaxed text-slate-300">
                  {form.description}
                </p>
              )}
              <div className="flex items-start gap-2 rounded-xl border border-amber-400/20 bg-amber-500/[0.06] p-3 text-xs text-amber-200/90">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <span>{form.non_binding_notice}</span>
              </div>
            </GlassCard>

            {/* Optional Respondent Details */}
            <GlassCard className="space-y-4">
              <h2 className="text-sm font-semibold text-white">
                Your Contact Details (Optional)
              </h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Your Name"
                  value={respondentName}
                  onChange={(e) => setRespondentName(e.target.value)}
                  placeholder="Alex Morgan"
                />
                <Input
                  label="Your Email"
                  type="email"
                  value={respondentEmail}
                  onChange={(e) => setRespondentEmail(e.target.value)}
                  placeholder="alex@company.com"
                />
              </div>
            </GlassCard>

            {/* Questions */}
            {(form.items || []).length === 0 ? (
              <GlassCard className="py-8 text-center text-sm text-slate-400">
                This clarification form has no questions configured.
              </GlassCard>
            ) : (
              <div className="space-y-4">
                {form.items.map((item, idx) => {
                  const value = answers[item.id] || '';
                  const errorMsg = fieldErrors[item.id];
                  const options = Array.isArray(item.options_json)
                    ? item.options_json
                    : [];

                  return (
                    <GlassCard key={item.id} className="space-y-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="space-y-1">
                          <label
                            htmlFor={`clarify-item-${item.id}`}
                            className="block text-sm font-medium text-white"
                          >
                            {idx + 1}. {item.prompt_text}
                            {item.is_required && (
                              <span className="ml-1 text-rose-400" aria-hidden="true">
                                *
                              </span>
                            )}
                          </label>
                          {item.helper_text && (
                            <p className="text-xs text-slate-400">
                              {item.helper_text}
                            </p>
                          )}
                        </div>
                        <Badge variant={item.is_required ? 'cyan' : 'neutral'}>
                          {item.is_required ? 'Required' : 'Optional'}
                        </Badge>
                      </div>

                      {item.field_type === 'SHORT_TEXT' && (
                        <Input
                          id={`clarify-item-${item.id}`}
                          value={value}
                          error={errorMsg}
                          onChange={(e) =>
                            handleAnswerChange(item.id, e.target.value)
                          }
                          placeholder="Enter your answer..."
                        />
                      )}

                      {item.field_type === 'LONG_TEXT' && (
                        <Textarea
                          id={`clarify-item-${item.id}`}
                          rows={3}
                          value={value}
                          error={errorMsg}
                          onChange={(e) =>
                            handleAnswerChange(item.id, e.target.value)
                          }
                          placeholder="Provide details..."
                        />
                      )}

                      {item.field_type === 'DATE' && (
                        <Input
                          id={`clarify-item-${item.id}`}
                          type="date"
                          icon={Calendar}
                          value={value}
                          error={errorMsg}
                          onChange={(e) =>
                            handleAnswerChange(item.id, e.target.value)
                          }
                        />
                      )}

                      {item.field_type === 'BUDGET' && (
                        <Input
                          id={`clarify-item-${item.id}`}
                          type="text"
                          icon={DollarSign}
                          value={value}
                          error={errorMsg}
                          onChange={(e) =>
                            handleAnswerChange(item.id, e.target.value)
                          }
                          placeholder="e.g. $5,000 or $5,000 - $8,000"
                        />
                      )}

                      {item.field_type === 'SINGLE_CHOICE' && (
                        <div className="space-y-2">
                          <div
                            role="radiogroup"
                            aria-label={item.prompt_text}
                            className="space-y-2"
                          >
                            {options.map((opt) => {
                              const selected = value === opt;
                              return (
                                <label
                                  key={opt}
                                  className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition ${
                                    selected
                                      ? 'border-cyan-400/50 bg-cyan-500/10 text-white'
                                      : 'border-white/10 bg-white/[0.02] text-slate-300 hover:bg-white/[0.05]'
                                  }`}
                                >
                                  <input
                                    type="radio"
                                    name={`clarify-choice-${item.id}`}
                                    value={opt}
                                    checked={selected}
                                    onChange={() =>
                                      handleAnswerChange(item.id, opt)
                                    }
                                    className="text-cyan-400 focus:ring-cyan-400/40"
                                  />
                                  <span>{opt}</span>
                                </label>
                              );
                            })}
                          </div>
                          {errorMsg && (
                            <p className="text-xs text-rose-400">{errorMsg}</p>
                          )}
                        </div>
                      )}
                    </GlassCard>
                  );
                })}
              </div>
            )}

            {submitError && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3.5 text-xs text-rose-300"
              >
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{submitError}</span>
              </div>
            )}

            <div className="flex justify-end">
              <Button
                type="submit"
                variant="primary"
                size="lg"
                disabled={submitting || (form.items || []).length === 0}
                icon={submitting ? Loader2 : Send}
                className={submitting ? '[&_svg:first-child]:animate-spin' : ''}
              >
                {submitting ? 'Submitting Answers...' : 'Submit Clarification'}
              </Button>
            </div>
          </form>
        )}
      </main>
    </div>
  );
}
