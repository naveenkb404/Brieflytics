export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || '/api/v1';

const AUTH_NO_REFRESH_PATHS = new Set([
  '/api/v1/auth/login',
  '/api/v1/auth/register',
  '/api/v1/auth/demo-login',
  '/api/v1/auth/refresh',
  '/api/v1/auth/logout',
]);

let activeRefreshPromise = null;

function buildApiUrl(path) {
  if (path.startsWith('/api/v1')) {
    if (API_BASE_URL === '/api/v1') return path;
    return `${API_BASE_URL.replace(/\/+$/, '')}${path.slice('/api/v1'.length)}`;
  }
  const normalizedBase = API_BASE_URL.replace(/\/api\/v1\/?$/, '');
  return `${normalizedBase}${path}`;
}

async function refreshSessionOnce() {
  if (!activeRefreshPromise) {
    activeRefreshPromise = fetch(buildApiUrl('/api/v1/auth/refresh'), {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({}),
    })
      .then((res) => res.ok)
      .catch(() => false)
      .finally(() => {
        activeRefreshPromise = null;
      });
  }
  return activeRefreshPromise;
}

/**
 * Fetch wrapper configured for same-origin HttpOnly cookie sessions across localhost and production.
 * Automatically attempts a single-flight /auth/refresh + retry on 401 for authenticated requests.
 * Never reads or writes authentication tokens in localStorage or sessionStorage.
 */
export async function apiFetch(path, options = {}) {
  const { headers = {}, body, credentials = 'include', _retried = false, ...rest } = options;
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;

  const response = await fetch(buildApiUrl(path), {
    ...rest,
    credentials,
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...headers,
    },
    body:
      body !== undefined && !isFormData && typeof body !== 'string'
        ? JSON.stringify(body)
        : body,
  });

  if (
    response.status === 401 &&
    credentials === 'include' &&
    !_retried &&
    !AUTH_NO_REFRESH_PATHS.has(path)
  ) {
    const refreshed = await refreshSessionOnce();
    if (refreshed) {
      return apiFetch(path, { ...options, _retried: true });
    }
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('briefready:session-expired'));
    }
  }

  const contentType = response.headers.get('content-type') || '';
  const isJson = contentType.includes('application/json');
  const data = isJson ? await response.json().catch(() => null) : null;

  if (!response.ok) {
    const detail =
      data?.error?.detail ||
      data?.detail ||
      `Request failed with status ${response.status}`;
    const err = new Error(typeof detail === 'string' ? detail : 'Request failed.');
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}
