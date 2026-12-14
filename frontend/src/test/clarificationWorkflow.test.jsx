import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from '../context/ThemeContext';
import { ToastProvider } from '../context/ToastContext';
import { AuthProvider } from '../context/AuthContext';
import { ProtectedRoute } from '../components/auth/ProtectedRoute';
import { PublicClarificationPage } from '../pages/PublicClarificationPage';
import { ClarificationFormBuilder } from '../components/clarification/ClarificationFormBuilder';
import { ClarificationReviewPanel } from '../components/clarification/ClarificationReviewPanel';
import { SignInPage } from '../pages/SignInPage';
import { ProfileSettingsPage } from '../pages/ProfileSettingsPage';
import { HeroSection } from '../components/landing/HeroSection';

function renderWithProviders(ui) {
  return render(
    <ThemeProvider>
      <ToastProvider>{ui}</ToastProvider>
    </ThemeProvider>
  );
}

describe('Smart Client Clarification Workflow Frontend', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('allows public access to /clarify/:token without authentication and redirects protected /alignment to /signin', async () => {
    global.fetch = vi.fn((url) => {
      if (String(url).includes('/api/v1/auth/me')) {
        return Promise.resolve({
          ok: false,
          status: 401,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ detail: 'Not authenticated' }),
        });
      }
      if (String(url).includes('/api/v1/clarify/public-tok-123')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'form-1',
              title: 'Scope Clarification',
              description: 'Answer below',
              project_name: 'Fitness Studio',
              status: 'PUBLISHED',
              allow_multiple_submissions: false,
              expires_at: null,
              non_binding_notice: 'Non-binding clarification notice.',
              items: [
                {
                  id: 'item-1',
                  prompt_text: 'Target launch date',
                  helper_text: 'YYYY-MM-DD',
                  field_type: 'DATE',
                  options_json: null,
                  is_required: true,
                  display_order: 0,
                },
              ],
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    // 1. Public route works unauthenticated
    const { unmount } = render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/clarify/public-tok-123']}>
              <Routes>
                <Route path="/clarify/:token" element={<PublicClarificationPage />} />
                <Route path="/signin" element={<div>Sign In Page</div>} />
              </Routes>
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    );

    expect(await screen.findByText('Scope Clarification')).toBeInTheDocument();
    expect(screen.getByText('Fitness Studio')).toBeInTheDocument();
    expect(screen.queryByText('Sign In Page')).not.toBeInTheDocument();
    unmount();

    // 2. Protected route redirects unauthenticated users to /signin
    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/alignment']}>
              <Routes>
                <Route path="/signin" element={<div>Sign In Page</div>} />
                <Route
                  path="/alignment"
                  element={
                    <ProtectedRoute>
                      <div>Protected Alignment Portal</div>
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
    expect(screen.queryByText('Protected Alignment Portal')).not.toBeInTheDocument();
  });

  it('renders all 5 field types, validates required fields, and submits public clarification answers', async () => {
    const fetchMock = vi.fn((url, opts = {}) => {
      if (String(url).endsWith('/api/v1/clarify/tok-all') && (!opts.method || opts.method === 'GET')) {
        expect(opts.credentials).toBe('omit');
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'form-all',
              title: 'Full Field Types Form',
              description: 'Complete all fields.',
              project_name: 'Acme Portal',
              status: 'PUBLISHED',
              allow_multiple_submissions: false,
              expires_at: null,
              non_binding_notice: 'Does not modify agreed scope automatically.',
              items: [
                { id: 'i-short', prompt_text: 'Primary contact', helper_text: null, field_type: 'SHORT_TEXT', options_json: null, is_required: true, display_order: 0 },
                { id: 'i-long', prompt_text: 'Design notes', helper_text: null, field_type: 'LONG_TEXT', options_json: null, is_required: false, display_order: 1 },
                { id: 'i-choice', prompt_text: 'Hosting provider', helper_text: null, field_type: 'SINGLE_CHOICE', options_json: ['Vercel', 'AWS'], is_required: true, display_order: 2 },
                { id: 'i-date', prompt_text: 'Launch date', helper_text: null, field_type: 'DATE', options_json: null, is_required: true, display_order: 3 },
                { id: 'i-budget', prompt_text: 'Approved budget', helper_text: null, field_type: 'BUDGET', options_json: null, is_required: true, display_order: 4 },
              ],
            }),
        });
      }
      if (String(url).endsWith('/api/v1/clarify/tok-all/submit') && opts.method === 'POST') {
        expect(opts.credentials).toBe('omit');
        return Promise.resolve({
          ok: true,
          status: 201,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              submission_id: 'sub-1',
              status: 'PENDING_REVIEW',
              submitted_at: '2026-12-10T12:00:00Z',
              answer_count: 4,
              message: 'Clarification responses submitted for developer review.',
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });
    global.fetch = fetchMock;

    renderWithProviders(
      <MemoryRouter initialEntries={['/clarify/tok-all']}>
        <Routes>
          <Route path="/clarify/:token" element={<PublicClarificationPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText('Full Field Types Form')).toBeInTheDocument();

    // Submit empty -> required validation error
    fireEvent.click(screen.getByRole('button', { name: /submit clarification/i }));
    expect(
      await screen.findByText(/complete all required fields/i)
    ).toBeInTheDocument();

    // Fill all required fields
    fireEvent.change(screen.getByLabelText(/primary contact/i), {
      target: { value: 'Alice Smith' },
    });
    fireEvent.click(screen.getByLabelText('Vercel'));
    fireEvent.change(screen.getByLabelText(/launch date/i), {
      target: { value: '2027-02-01' },
    });
    fireEvent.change(screen.getByLabelText(/approved budget/i), {
      target: { value: '$10,000' },
    });

    fireEvent.click(screen.getByRole('button', { name: /submit clarification/i }));

    expect(
      await screen.findByText('Clarification Responses Submitted')
    ).toBeInTheDocument();
    expect(
      screen.getByText(/do not automatically change the agreed project scope/i)
    ).toBeInTheDocument();
  });

  it('handles 404, 410, and 403 public link errors gracefully', async () => {
    for (const [status, expectedHeading] of [
      [404, 'Clarification Link Not Found'],
      [410, 'Clarification Link Expired'],
      [403, 'Clarification Form Unavailable'],
    ]) {
      global.fetch = vi.fn(() =>
        Promise.resolve({
          ok: false,
          status,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ detail: 'Link error' }),
        })
      );

      const { unmount } = renderWithProviders(
        <MemoryRouter initialEntries={['/clarify/bad-tok']}>
          <Routes>
            <Route path="/clarify/:token" element={<PublicClarificationPage />} />
          </Routes>
        </MemoryRouter>
      );

      expect(await screen.findByText(expectedHeading)).toBeInTheDocument();
      unmount();
    }
  });

  it('creates draft form, publishes it, and displays the share link in ClarificationFormBuilder', async () => {
    const onFormsUpdated = vi.fn();
    global.fetch = vi.fn((url, opts = {}) => {
      if (String(url).endsWith('/api/v1/projects/proj-1/clarification-forms') && opts.method === 'POST') {
        expect(opts.credentials).toBe('include');
        return Promise.resolve({
          ok: true,
          status: 201,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              share_token: 'tok-generated-xyz',
              expires_at: '2026-12-17T00:00:00Z',
              form: {
                id: 'form-draft-1',
                project_id: 'proj-1',
                brief_id: 'brief-1',
                alignment_id: 'align-1',
                title: 'Project Scope Clarification Form',
                description: 'Desc',
                status: 'DRAFT',
                allow_multiple_submissions: false,
                created_at: '2026-12-10T10:00:00Z',
                updated_at: '2026-12-10T10:00:00Z',
                items: [],
              },
            }),
        });
      }
      if (String(url).endsWith('/api/v1/clarification-forms/form-draft-1/publish')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'form-draft-1',
              project_id: 'proj-1',
              brief_id: 'brief-1',
              alignment_id: 'align-1',
              title: 'Project Scope Clarification Form',
              description: 'Desc',
              status: 'PUBLISHED',
              allow_multiple_submissions: false,
              created_at: '2026-12-10T10:00:00Z',
              updated_at: '2026-12-10T10:05:00Z',
              items: [],
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    const draftForm = {
      id: 'form-draft-1',
      title: 'Project Scope Clarification Form',
      status: 'DRAFT',
      allow_multiple_submissions: false,
      created_at: '2026-12-10T10:00:00Z',
      items: [{ id: 'it-1' }],
    };

    renderWithProviders(
      <ClarificationFormBuilder
        projectId="proj-1"
        briefId="brief-1"
        questions={[
          {
            id: 'q-1',
            question: 'What is the approved project budget?',
            why: 'Budget is missing.',
            resolved: false,
          },
        ]}
        requirements={[
          {
            id: 'r-1',
            title: 'Modern website',
            status: 'unclear',
            explanation: 'Too subjective.',
            isResolved: false,
          },
        ]}
        forms={[draftForm]}
        onFormsUpdated={onFormsUpdated}
      />
    );

    // Save as Draft
    fireEvent.click(screen.getByRole('button', { name: /save as draft/i }));
    expect(
      await screen.findByText('Clarification Form Saved as Draft')
    ).toBeInTheDocument();
    expect(screen.getByText(/\/clarify\/tok-generated-xyz/)).toBeInTheDocument();

    // Publish existing draft
    fireEvent.click(screen.getByRole('button', { name: /publish form/i }));
    await waitFor(() => {
      expect(onFormsUpdated).toHaveBeenCalledWith(
        expect.objectContaining({ id: 'form-draft-1', status: 'PUBLISHED' }),
        true
      );
    });
  });

  it('renders client responses, requires confirmation before approving, respects immutability, and shows audit history', async () => {
    const onReviewCompleted = vi.fn();
    global.fetch = vi.fn((url, opts = {}) => {
      if (String(url).endsWith('/api/v1/clarification-responses/resp-1/review') && opts.method === 'POST') {
        expect(opts.credentials).toBe('include');
        const body = JSON.parse(opts.body);
        expect(body.action).toBe('APPROVED');
        expect(body.notes).toBe('Confirmed with client.');
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'resp-1',
              review_status: 'APPROVED',
              reviewer_notes: 'Confirmed with client.',
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    renderWithProviders(
      <ClarificationReviewPanel
        submissions={[
          {
            id: 'sub-1',
            form_id: 'form-1',
            alignment_id: 'align-1',
            respondent_name: 'Alice Client',
            respondent_email: 'alice@example.com',
            status: 'PARTIALLY_REVIEWED',
            submitted_at: '2026-12-10T11:00:00Z',
            responses: [
              {
                id: 'resp-1',
                requirement_id: 'req-1',
                question_id: null,
                form_item_id: 'item-1',
                response_text: '$12,000 total budget',
                review_status: 'PENDING_REVIEW',
                reviewer_notes: null,
                reviewed_at: null,
              },
              {
                id: 'resp-2',
                requirement_id: null,
                question_id: null,
                form_item_id: null,
                response_text: '2027-03-01',
                review_status: 'APPROVED',
                reviewer_notes: 'Locked in',
                reviewed_at: '2026-12-10T11:30:00Z',
              },
            ],
          },
        ]}
        requirements={[
          {
            id: 'req-1',
            title: 'Approved budget',
            status: 'missing',
            sourcePhrase: 'Budget TBD',
          },
        ]}
        forms={[
          {
            id: 'form-1',
            items: [{ id: 'item-1', prompt_text: 'What is the approved budget?' }],
          },
        ]}
        auditLogs={[
          {
            id: 'log-1',
            project_id: 'proj-1',
            response_id: 'resp-2',
            actor_id: 'user-12345678',
            action: 'APPROVED',
            previous_state: { review_status: 'PENDING_REVIEW' },
            new_state: { review_status: 'APPROVED' },
            notes: 'Locked in',
            created_at: '2026-12-10T11:30:00Z',
          },
        ]}
        onReviewCompleted={onReviewCompleted}
      />
    );

    // Finalized decision indicator shown for resp-2
    expect(screen.getByText(/finalized decision \(immutable\)/i)).toBeInTheDocument();
    // Original source excerpt shown
    expect(screen.getByText(/Budget TBD/)).toBeInTheDocument();
    // Audit log shown
    expect(screen.getByText(/PENDING_REVIEW → APPROVED/)).toBeInTheDocument();

    // Enter notes and click Approve -> confirmation appears
    fireEvent.change(screen.getByLabelText(/reviewer notes/i), {
      target: { value: 'Confirmed with client.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /^approve$/i }));
    expect(
      await screen.findByText(/confirm finalizing this decision/i)
    ).toBeInTheDocument();

    // Confirm approval
    fireEvent.click(screen.getByRole('button', { name: /confirm approved/i }));
    await waitFor(() => {
      expect(onReviewCompleted).toHaveBeenCalledTimes(1);
    });
  });

  it('renders Continue with Google on SignInPage and displays OAuth conflict error safely', async () => {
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
            <MemoryRouter initialEntries={['/signin?error=account_exists_use_password']}>
              <Routes>
                <Route path="/signin" element={<SignInPage />} />
              </Routes>
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    );

    const assignMock = vi.fn();
    Object.defineProperty(window, 'location', {
      value: { ...window.location, assign: assignMock },
      writable: true,
    });

    const googleButton = await screen.findByRole('button', { name: /continue with google/i });
    expect(googleButton).toBeInTheDocument();
    expect(
      screen.getByText(/an account with this email already exists/i)
    ).toBeInTheDocument();

    fireEvent.click(googleButton);
    expect(assignMock).toHaveBeenCalledWith('/api/v1/auth/google/login?next=%2Fworkspace');
  });

  it('updates profile name and logs out from ProfileSettingsPage', async () => {
    global.fetch = vi.fn((url, opts = {}) => {
      const target = String(url);
      if (target.endsWith('/api/v1/auth/me') && (!opts.method || opts.method === 'GET')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'u-1',
              name: 'Alex Lin',
              email: 'alex@brieflytics.io',
              auth_provider: 'local',
              avatar_url: null,
              is_active: true,
            }),
        });
      }
      if (target.endsWith('/api/v1/auth/me') && opts.method === 'PATCH') {
        const body = JSON.parse(opts.body);
        expect(body.name).toBe('Alex Updated');
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () =>
            Promise.resolve({
              id: 'u-1',
              name: 'Alex Updated',
              email: 'alex@brieflytics.io',
              auth_provider: 'local',
              avatar_url: null,
              is_active: true,
            }),
        });
      }
      if (target.endsWith('/api/v1/auth/logout') && opts.method === 'POST') {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ message: 'Logged out successfully.' }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${target}`));
    });

    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/workspace/settings']}>
              <Routes>
                <Route path="/workspace/settings" element={<ProfileSettingsPage />} />
                <Route path="/signin" element={<div>Sign In Destination</div>} />
              </Routes>
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    );

    const nameInput = await screen.findByDisplayValue('Alex Lin');
    expect(nameInput).toBeInTheDocument();

    fireEvent.change(nameInput, { target: { value: 'Alex Updated' } });
    fireEvent.click(screen.getByRole('button', { name: /save changes/i }));

    await waitFor(() => {
      expect(screen.getByText('Alex Updated')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /log out/i }));
    expect(await screen.findByText('Sign In Destination')).toBeInTheDocument();
  });

  it('renders HeroSection 3D tiles cleanly in light mode', () => {
    localStorage.setItem('briefready_theme', 'light');
    render(
      <ThemeProvider>
        <MemoryRouter>
          <HeroSection />
        </MemoryRouter>
      </ThemeProvider>
    );

    expect(screen.getByText(/Scope Clarity Index/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Evidence-Linked Insights/i })).toBeInTheDocument();
    localStorage.removeItem('briefready_theme');
  });
});
