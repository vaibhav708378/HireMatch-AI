/**
 * Centralized REST API client for HireMatch-AI backend.
 * Uses Vite's /api proxy in development or VITE_API_URL when configured.
 */

const TOKEN_KEY = 'hirematch_access_token';
const USER_KEY = 'hirematch_user';

export function getApiBase() {
  const configured = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL;
  if (configured && configured.trim()) {
    return configured.replace(/\/+$/, '');
  }
  return '/api';
}

export function getStoredToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || '';
  } catch {
    return '';
  }
}

export function setStoredSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function clearStoredSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export async function apiRequest(path, options = {}) {
  const base = getApiBase();
  const url = `${base}${path.startsWith('/') ? path : `/${path}`}`;
  const token = getStoredToken();

  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body !== undefined && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  let response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
      body:
        options.body instanceof FormData || typeof options.body === 'string' || options.body === undefined
          ? options.body
          : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(
      'Unable to reach the HireMatch-AI backend server. Ensure FastAPI is running on port 8000.',
      0
    );
  }

  if (options.rawResponse) {
    if (!response.ok) {
      throw new ApiError(`Request failed (${response.status})`, response.status);
    }
    return response;
  }

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await response.json().catch(() => null);
  } else {
    const text = await response.text().catch(() => '');
    data = text ? { detail: text } : null;
  }

  if (!response.ok) {
    const detail = data?.detail || `Request failed with status ${response.status}.`;
    if (response.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
      window.dispatchEvent(new CustomEvent('hirematch:unauthorized'));
    }
    throw new ApiError(detail, response.status, data);
  }

  return data;
}

export const api = {
  get: (path) => apiRequest(path, { method: 'GET' }),
  post: (path, body) => apiRequest(path, { method: 'POST', body }),
  put: (path, body) => apiRequest(path, { method: 'PUT', body }),
  patch: (path, body) => apiRequest(path, { method: 'PATCH', body }),
  del: (path) => apiRequest(path, { method: 'DELETE' }),
  upload: (path, formData, method = 'POST') =>
    apiRequest(path, { method, body: formData }),
  download: (path) => apiRequest(path, { method: 'GET', rawResponse: true }),
};
