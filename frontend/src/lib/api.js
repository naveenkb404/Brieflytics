const isLocalHost =
  typeof window !== 'undefined' &&
  (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1');

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (isLocalHost ? 'http://localhost:8000' : 'https://brieflytics.onrender.com');

/**
 * Fetch wrapper configured for HttpOnly cookie sessions across localhost and production.
 * Never reads or writes authentication tokens in localStorage or sessionStorage.
 */
export async function apiFetch(path, options = {}) {
  const { headers = {}, body, credentials = 'include', ...rest } = options;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    credentials,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
    body: body !== undefined && typeof body !== 'string' ? JSON.stringify(body) : body,
  });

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
