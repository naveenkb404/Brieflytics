import fs from 'node:fs';
import path from 'node:path';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { API_BASE_URL, apiFetch } from '../lib/api';
import { submitPublicClarificationForm } from '../lib/clarificationApi';

describe('Same-Origin API Proxy & Configuration', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('uses /api/v1 relative base URL and sends credentials=include by default', async () => {
    expect(API_BASE_URL).toBe('/api/v1');

    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: () => Promise.resolve({ id: 'user-1' }),
      })
    );

    await apiFetch('/api/v1/auth/me');
    expect(global.fetch).toHaveBeenCalledWith(
      '/api/v1/auth/me',
      expect.objectContaining({
        credentials: 'include',
      })
    );
  });

  it('routes refresh requests through the same-origin /api/v1 proxy with credentials', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: () => Promise.resolve({ user: { id: 'user-1' } }),
      })
    );

    await apiFetch('/api/v1/auth/refresh', { method: 'POST', body: {} });
    const [calledUrl, calledOpts] = global.fetch.mock.calls[0];
    expect(calledUrl).toBe('/api/v1/auth/refresh');
    expect(calledUrl).not.toContain('onrender.com');
    expect(calledOpts.credentials).toBe('include');
  });

  it('routes public clarification submissions through the same-origin /api/v1 proxy', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 201,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: () => Promise.resolve({ submission_id: 'sub-1' }),
      })
    );

    await submitPublicClarificationForm('tok-123', {
      answers: [{ form_item_id: 'item-1', response_text: 'Answer' }],
    });

    const [calledUrl] = global.fetch.mock.calls[0];
    expect(calledUrl).toBe('/api/v1/clarify/tok-123/submit');
    expect(calledUrl).not.toContain('onrender.com');
  });

  it('has zero direct Render API references in browser-facing frontend/src code', () => {
    const srcRoot = path.resolve(__dirname, '..');
    const stack = [srcRoot];
    const matches = [];

    while (stack.length > 0) {
      const dir = stack.pop();
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) {
          if (entry.name !== 'test') stack.push(full);
        } else if (/\.(js|jsx|ts|tsx)$/.test(entry.name)) {
          const content = fs.readFileSync(full, 'utf8');
          if (content.includes('onrender.com')) {
            matches.push(full);
          }
        }
      }
    }

    expect(matches).toEqual([]);
  });

  it('configures Vercel API proxy rewrite before SPA fallback and Vite local /api proxy without conflicts', () => {
    const frontendRoot = path.resolve(__dirname, '../..');
    const vercelConfig = JSON.parse(
      fs.readFileSync(path.join(frontendRoot, 'vercel.json'), 'utf8')
    );

    expect(Array.isArray(vercelConfig.rewrites)).toBe(true);
    expect(vercelConfig.rewrites.length).toBe(2);

    const [apiRule, spaRule] = vercelConfig.rewrites;
    expect(apiRule.source).toBe('/api/:path*');
    expect(apiRule.destination).toBe('https://brieflytics.onrender.com/api/:path*');
    expect(spaRule.destination).toBe('/index.html');
    expect(spaRule.source).toContain('api/');

    const viteConfigText = fs.readFileSync(
      path.join(frontendRoot, 'vite.config.js'),
      'utf8'
    );
    expect(viteConfigText).toContain("'/api'");
    expect(viteConfigText).toContain('http://localhost:8000');
  });

  it('uses /api/v1/projects without trailing slash for collection list and create requests', () => {
    const briefContextPath = path.resolve(__dirname, '../context/BriefContext.jsx');
    const content = fs.readFileSync(briefContextPath, 'utf8');

    expect(content).toContain("apiFetch('/api/v1/projects?skip=0&limit=50')");
    expect(content).toContain("apiFetch('/api/v1/projects', {");
    expect(content).not.toContain("'/api/v1/projects/'");
    expect(content).not.toContain("'/api/v1/projects/?");
    expect(content).toContain('`/api/v1/submissions?project_id=${projectId}&skip=0&limit=1`');
    expect(content).toContain("apiFetch('/api/v1/submissions', {");
    expect(content).not.toContain("'/api/v1/submissions/'");
  });

  it('automatically refreshes once on 401 and retries PATCH /api/v1/briefs/:id (single-flight)', async () => {
    let briefCalls = 0;
    let refreshCalls = 0;

    global.fetch = vi.fn((url, opts = {}) => {
      if (url === '/api/v1/auth/refresh' && opts.method === 'POST') {
        refreshCalls += 1;
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ user: { id: 'user-1' } }),
        });
      }
      if (url === '/api/v1/briefs/brief-1' && opts.method === 'PATCH') {
        briefCalls += 1;
        if (briefCalls <= 2) {
          return Promise.resolve({
            ok: false,
            status: 401,
            headers: new Headers({ 'content-type': 'application/json' }),
            json: () => Promise.resolve({ detail: 'Access token has expired.' }),
          });
        }
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ id: 'brief-1', project_overview: 'Updated' }),
        });
      }
      return Promise.reject(new Error(`Unexpected fetch: ${url}`));
    });

    const [r1, r2] = await Promise.all([
      apiFetch('/api/v1/briefs/brief-1', { method: 'PATCH', body: { project_overview: 'Updated' } }),
      apiFetch('/api/v1/briefs/brief-1', { method: 'PATCH', body: { project_overview: 'Updated' } }),
    ]);

    expect(refreshCalls).toBe(1);
    expect(r1.project_overview).toBe('Updated');
    expect(r2.project_overview).toBe('Updated');
  });

  it('dispatches briefready:session-expired when 401 refresh fails', async () => {
    const expiredHandler = vi.fn();
    window.addEventListener('briefready:session-expired', expiredHandler);

    global.fetch = vi.fn((url) => {
      if (url === '/api/v1/auth/refresh') {
        return Promise.resolve({
          ok: false,
          status: 401,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: () => Promise.resolve({ detail: 'Refresh expired' }),
        });
      }
      return Promise.resolve({
        ok: false,
        status: 401,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: () => Promise.resolve({ detail: 'Unauthorized' }),
      });
    });

    await expect(
      apiFetch('/api/v1/briefs/brief-1', { method: 'PATCH', body: {} })
    ).rejects.toThrow(/Unauthorized/i);

    expect(expiredHandler).toHaveBeenCalledTimes(1);
    window.removeEventListener('briefready:session-expired', expiredHandler);
  });
});
