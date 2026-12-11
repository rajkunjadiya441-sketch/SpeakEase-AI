<<<<<<< HEAD
/**
 * SpeakEase AI HTTP API Client.
 * Supports GET, POST, PUT, PATCH, DELETE, Bearer authorization, JSON & FormData,
 * AbortSignal cancellation, and FastAPI error normalization.
 * Never silently falls back to mock data when API requests fail.
 */

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');
const TOKEN_STORAGE_KEY = 'speakease_access_token_v1';
const USER_STORAGE_KEY = 'speakease_auth_user_v1';

let demoBootstrapPromise = null;

function extractErrorMessage(body, status) {
  if (!body || typeof body !== 'object') {
    return `Request failed with status ${status}`;
  }
  if (typeof body.detail === 'string' && body.detail.trim()) {
    return body.detail;
  }
  if (Array.isArray(body.detail) && body.detail.length > 0) {
    return body.detail
      .map((item) => item?.msg || JSON.stringify(item))
      .filter(Boolean)
      .join('; ');
  }
  if (typeof body.message === 'string' && body.message.trim()) {
    return body.message;
  }
  return `Request failed with status ${status}`;
}

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export const apiClient = {
  baseUrl: BASE_URL,

  getToken() {
    try {
      return localStorage.getItem(TOKEN_STORAGE_KEY) || '';
    } catch {
      return '';
    }
  },

  setSession(token, user = null) {
    try {
      if (token) {
        localStorage.setItem(TOKEN_STORAGE_KEY, token);
      } else {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
      }
      if (user) {
        localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
      } else if (!token) {
        localStorage.removeItem(USER_STORAGE_KEY);
      }
      window.dispatchEvent(new Event('adaptsynthetix:auth'));
    } catch {
      // Ignore storage write errors in restricted environments
    }
  },

  getStoredUser() {
    try {
      const raw = localStorage.getItem(USER_STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  clearSession() {
    this.setSession('', null);
  },

  async ensureAuthToken() {
    const existing = this.getToken();
    if (existing) return existing;

    if (!demoBootstrapPromise) {
      demoBootstrapPromise = (async () => {
        const response = await fetch(`${this.baseUrl}/auth/demo-session`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ role: 'therapist' }),
        });
        if (!response.ok) {
          const body = await response.json().catch(() => ({}));
          throw new ApiError(
            extractErrorMessage(body, response.status),
            response.status,
            body
          );
        }
        const data = await response.json();
        this.setSession(data.access_token, data.user);
        return data.access_token;
      })().finally(() => {
        demoBootstrapPromise = null;
      });
    }

    return demoBootstrapPromise;
  },

  async request(endpoint, options = {}) {
    const {
      skipAuth = false,
      timeoutMs = 30000,
      signal: externalSignal,
      headers: customHeaders = {},
      body,
      ...fetchOptions
    } = options;

    const url = `${this.baseUrl}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
    const headers = {
      Accept: 'application/json',
      ...customHeaders,
    };

    const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
    if (!isFormData && body !== undefined && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    if (!skipAuth && !headers.Authorization) {
      const token = await this.ensureAuthToken();
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
    }

    const controller = new AbortController();
    const onAbort = () => controller.abort();
    externalSignal?.addEventListener('abort', onAbort, { once: true });
    const timer = timeoutMs > 0 ? setTimeout(() => controller.abort(), timeoutMs) : null;

    try {
      const response = await fetch(url, {
        ...fetchOptions,
        body,
        headers,
        signal: controller.signal,
      });

      if (response.status === 204) {
        return null;
      }

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        if (response.status === 401 && !skipAuth) {
          this.clearSession();
          if (!options._retriedAuth) {
            try {
              const refreshedToken = await this.ensureAuthToken();
              if (refreshedToken) {
                return await this.request(endpoint, { ...options, _retriedAuth: true });
              }
            } catch {
              // Fall through to throw the original 401 ApiError
            }
          }
        }
        throw new ApiError(extractErrorMessage(data, response.status), response.status, data);
      }

      return data;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (error?.name === 'AbortError') {
        throw new ApiError('Request was cancelled or timed out.', 408);
      }
      throw new ApiError(
        'Could not reach the SpeakEase backend API. Check that the server is running.',
        0
      );
    } finally {
      if (timer) clearTimeout(timer);
      externalSignal?.removeEventListener('abort', onAbort);
    }
  },

  get(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'GET' });
  },

  post(endpoint, payload, options = {}) {
    const body = payload instanceof FormData ? payload : JSON.stringify(payload);
    return this.request(endpoint, { ...options, method: 'POST', body });
  },

  put(endpoint, payload, options = {}) {
    const body = payload instanceof FormData ? payload : JSON.stringify(payload);
    return this.request(endpoint, { ...options, method: 'PUT', body });
  },

  patch(endpoint, payload, options = {}) {
    const body = payload === undefined ? undefined : payload instanceof FormData ? payload : JSON.stringify(payload);
    return this.request(endpoint, { ...options, method: 'PATCH', body });
  },

  delete(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'DELETE' });
  },

  mockDelay(ms = 180) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  },
};
=======
/**
 * Adapt Synthetix API Client
 * Configured for future FastAPI backend integration.
 * In Phase 1, routes through mock service handlers with realistic async latency.
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false'; // default to mock in Phase 1

export const apiClient = {
  baseUrl: BASE_URL,
  useMock: USE_MOCK,

  /**
   * Generic request helper ready for FastAPI endpoints
   */
  async request(endpoint, options = {}) {
    if (this.useMock) {
      throw new Error(`API client is running in mock mode. Endpoint ${endpoint} should be handled by service layer.`);
    }

    const url = `${this.baseUrl}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      const error = new Error(errorBody.message || `Request failed with status ${response.status}`);
      error.status = response.status;
      error.data = errorBody;
      throw error;
    }

    return response.json();
  },

  /**
   * Helper simulating network latency for mock calls
   */
  async mockDelay(ms = 180) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  },
};
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
