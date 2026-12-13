import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from '../context/ThemeContext';
import { ToastProvider } from '../context/ToastContext';
import { AuthProvider } from '../context/AuthContext';
import { ProtectedRoute } from '../components/auth/ProtectedRoute';
import { ApprovedClarificationsPanel } from '../components/clarification/ApprovedClarificationsPanel';
import { ScopeVersionHistoryPanel } from '../components/clarification/ScopeVersionHistoryPanel';
import { ClarificationTraceabilityPanel } from '../components/clarification/ClarificationTraceabilityPanel';
import { ProjectBriefPage } from '../pages/ProjectBriefPage';
import * as BriefContextModule from '../context/BriefContext';

function renderWithProviders(ui) {
  return render(
    <ThemeProvider>
      <ToastProvider>{ui}</ToastProvider>
    </ThemeProvider>
  );
}

const SAMPLE_APPROVED = [
  {
    id: 'app-1',
    project_id: 'proj-1',
    brief_id: 'brief-1',
    response_id: 'resp-1',
    requirement_id: 'req-1',
    question_id: null,
    original_source_excerpt: 'as quickly as possible',
    approved_text: '2027-04-15',
    approved_by_id: 'dev-12345678',
    approved_at: '2026-12-10T10:00:00Z',
    application_status: 'PENDING_APPLICATION',
    applied_scope_version_id: null,
    applied_by_id: null,
    applied_at: null,
    target_section: null,
    is_scope_change: false,
    audit_metadata: {
      original_title: 'Target timeline',
      original_classification: 'UNCLEAR',
    },
  },
  {
    id: 'app-2',
    project_id: 'proj-1',
    brief_id: 'brief-1',
    response_id: 'resp-2',
    requirement_id: null,
    question_id: null,
    original_source_excerpt: null,
    approved_text: 'Keep brand palette dark navy.',
    approved_by_id: 'dev-12345678',
    approved_at: '2026-12-10T09:00:00Z',
    application_status: 'APPLIED',
    applied_scope_version_id: 'ver-2',
    applied_by_id: 'dev-12345678',
    applied_at: '2026-12-10T09:30:00Z',
    target_section: 'approved_clarifications_only',
    is_scope_change: false,
    audit_metadata: {
      original_title: 'Design preference',
    },
  },
];

describe('Phase 6 Scope Application, Versioning & Traceability', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('filters pending and applied clarifications, requires confirmation, applies to scope, and handles 409 conflicts', async () => {
    const onApplied = vi.fn();
    let callCount = 0;

    global.fetch = vi.fn((url, opts = {}) => {
      if (String(url).includes('/api/v1/clarification-responses/resp-1/apply') && opts.method === 'POST') {
        expect(opts.credentials).toBe('include');
        callCount += 1;
        if (callCount === 1) {
          return Promise.resolve({
            ok: true,
            status: 200,
            headers: new Headers({ 'content-type': 'application/json' }),
            json: () =>
              Promise.resolve({
                approved_clarification: {
                  ...SAMPLE_APPROVED[0],
                  application_status: 'APPLIED',
                  target_section: 'timeline',
                },
                scope_version: {
                  id: 'ver-3',
                  project_id: 'proj-1',
                  brief_id: 'brief-1',
                  version_number: 3,
                  version_snapshot: {},
                  created_at: '2026-12-10T11:00:00Z',
                },
                updated_brief_section: 'timeline',
                is_scope_change: false,
              }),
          });
        }
        return Promise.resolve({
          ok: false,
          status: 409,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              detail: 'This approved clarification has already been applied to project scope.',
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    renderWithProviders(
      <ApprovedClarificationsPanel
        approvedClarifications={SAMPLE_APPROVED}
        onApplied={onApplied}
      />
    );

    // Filter to Pending (1) -> Applied item hidden
    fireEvent.click(screen.getByRole('button', { name: /pending \(1\)/i }));
    expect(screen.getByText('2027-04-15')).toBeInTheDocument();
    expect(screen.queryByText('Keep brand palette dark navy.')).not.toBeInTheDocument();

    // Filter to Applied (1) -> Pending item hidden
    fireEvent.click(screen.getByRole('button', { name: /applied \(1\)/i }));
    expect(screen.getByText('Keep brand palette dark navy.')).toBeInTheDocument();
    expect(screen.queryByText('2027-04-15')).not.toBeInTheDocument();

    // Back to All and apply Pending item
    fireEvent.click(screen.getByRole('button', { name: /all \(2\)/i }));
    expect(screen.getByText(/as quickly as possible/)).toBeInTheDocument();

    // Select supplementary section to verify hint updates
    const selectEl = screen.getByLabelText(/target scope section/i);
    fireEvent.change(selectEl, { target: { value: 'supplementary_clarification' } });
    expect(
      screen.getByText(/without modifying Project Brief text/i)
    ).toBeInTheDocument();

    // Confirmation required before applying
    fireEvent.click(screen.getByRole('button', { name: /apply to scope/i }));
    expect(
      await screen.findByText(/confirm applying this clarification to project scope/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /confirm apply to scope/i }));
    await waitFor(() => {
      expect(onApplied).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText('Resulting Version v3')).toBeInTheDocument();

    // Simulate 409 duplicate conflict if user tries again on stale UI state
    fireEvent.click(screen.getByRole('button', { name: /apply to scope/i }));
    fireEvent.click(screen.getByRole('button', { name: /confirm apply to scope/i }));
    const alertEl = await screen.findByRole('alert');
    expect(alertEl).toHaveTextContent(/already been applied to project scope/i);
  });

  it('renders immutable ScopeVersionHistoryPanel with read-only historical versions and snapshot details', async () => {
    renderWithProviders(
      <ScopeVersionHistoryPanel
        versions={[
          {
            id: 'ver-1',
            project_id: 'proj-1',
            brief_id: 'brief-1',
            previous_version_id: null,
            created_by_id: 'dev-12345678',
            version_number: 1,
            version_snapshot: {
              source: 'brief_generation',
              brief_snapshot: { project_overview: 'Initial overview' },
            },
            created_at: '2026-12-10T08:00:00Z',
          },
          {
            id: 'ver-2',
            project_id: 'proj-1',
            brief_id: 'brief-1',
            previous_version_id: 'ver-1',
            created_by_id: 'dev-12345678',
            version_number: 2,
            version_snapshot: {
              source: 'clarification_application',
              previous_version_number: 1,
              is_scope_change: true,
              approved_clarification_ids: ['app-1'],
              brief_snapshot: { timeline: '2027-04-15' },
              checklist_snapshot: [
                { id: 'c1', title: 'Homepage', is_confirmed: true, is_completed: false },
              ],
            },
            created_at: '2026-12-10T09:00:00Z',
          },
        ]}
      />
    );

    expect(screen.getByText('Current Scope Version')).toBeInTheDocument();
    expect(screen.getByText('Historical (Read-Only)')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /delete|rollback|edit/i })).not.toBeInTheDocument();

    const viewButtons = screen.getAllByRole('button', { name: /view snapshot/i });
    fireEvent.click(viewButtons[0]);
    expect(await screen.findByText('2027-04-15')).toBeInTheDocument();
    expect(screen.getByText(/Deliverables Snapshot \(1\)/)).toBeInTheDocument();
  });

  it('renders ClarificationTraceabilityPanel distinguishing original evidence, scope changes, and supplementary clarifications', () => {
    renderWithProviders(
      <ClarificationTraceabilityPanel
        traceability={[
          {
            approved_clarification: {
              ...SAMPLE_APPROVED[0],
              application_status: 'APPLIED',
              target_section: 'scope_boundaries',
              is_scope_change: true,
              applied_at: '2026-12-10T10:30:00Z',
            },
            requirement_title: 'Target timeline',
            requirement_classification: 'UNCLEAR',
            original_source_excerpt: 'as quickly as possible',
            question_text: null,
            scope_version_number: 2,
          },
          {
            approved_clarification: SAMPLE_APPROVED[1],
            requirement_title: null,
            requirement_classification: null,
            original_source_excerpt: null,
            question_text: 'Any design preferences?',
            scope_version_number: 3,
          },
        ]}
      />
    );

    expect(screen.getByText('Applied Scope Change')).toBeInTheDocument();
    expect(screen.getByText('Supplementary Clarification')).toBeInTheDocument();
    expect(screen.getByText(/as quickly as possible/)).toBeInTheDocument();
    expect(screen.getByText('Scope v2.0')).toBeInTheDocument();
    expect(screen.getByText('Scope v3.0')).toBeInTheDocument();
  });

  it('displays current scope version and applied/supplementary clarifications in ProjectBriefPage without altering deliverables', async () => {
    vi.spyOn(BriefContextModule, 'useBrief').mockReturnValue({
      activeProject: { id: 'proj-1', project_name: 'Fitness Studio' },
      briefDoc: {
        id: 'brief-1',
        projectOverview: 'Fitness website',
        projectObjectives: 'Launch site',
        confirmedDeliverables: '- Homepage',
        featuresAndRequirements: '- Homepage',
        contentResponsibilities: 'To be confirmed',
        technicalConstraints: 'Responsive',
        timeline: 'Confirmed clarification: 2027-04-15',
        scopeBoundaries: 'Protected',
        definitionOfDone: 'Signed off',
        unresolvedDecisions: 'Budget',
      },
      deliverables: [
        { id: 'd1', label: 'Homepage', done: false, unresolved: false },
      ],
      saveBrief: vi.fn(),
      addDeliverable: vi.fn(),
      toggleDeliverable: vi.fn(),
      editDeliverable: vi.fn(),
      deleteDeliverable: vi.fn(),
    });

    global.fetch = vi.fn((url) => {
      if (String(url).includes('/approved-clarifications')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve([
              {
                ...SAMPLE_APPROVED[0],
                application_status: 'APPLIED',
                target_section: 'timeline',
                is_scope_change: false,
              },
              SAMPLE_APPROVED[1],
            ]),
        });
      }
      if (String(url).includes('/scope-versions')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve([{ id: 'ver-2', version_number: 2 }]),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    renderWithProviders(
      <MemoryRouter>
        <ProjectBriefPage />
      </MemoryRouter>
    );

    expect(await screen.findByText('Scope v2.0')).toBeInTheDocument();
    expect(screen.getByText('Brief Scope Updates')).toBeInTheDocument();
    expect(
      screen.getByText(/Supplementary Clarifications \(Recorded Evidence Only\)/)
    ).toBeInTheDocument();
    expect(screen.getByText('Homepage')).toBeInTheDocument();
  });

  it('keeps /brief protected behind authentication', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: false,
        status: 401,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: () => Promise.resolve({ detail: 'Not authenticated' }),
      })
    );

    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/brief']}>
              <Routes>
                <Route path="/signin" element={<div>Sign In Page</div>} />
                <Route
                  path="/brief"
                  element={
                    <ProtectedRoute>
                      <div>Protected Brief</div>
                    </ProtectedRoute>
                  }
                />
              </Routes>
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    );

    expect(await screen.findByText('Sign In Page')).toBeInTheDocument();
  });
});
