import { withRequestTimeout } from '../utils/requestTimeout';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000';

// Sends API requests and normalizes JSON, text, HTTP, and authentication errors.
async function request(endpoint, options = {}) {
  // Start with JSON headers and merge any caller-specific headers.
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };
  const token = localStorage.getItem('ad_token');

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const { timeoutMs, signal, ...fetchOptions } = options;
  const { response, responseText } = await withRequestTimeout(
    timeoutMs,
    async (requestSignal) => {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...fetchOptions,
        headers,
        ...(requestSignal ? { signal: requestSignal } : {}),
      });
      return { response, responseText: await response.text() };
    },
    signal,
  );
  let data = {};

  // Accept JSON responses normally and fall back to a plain-text message for other responses.
  if (responseText) {
    try {
      data = JSON.parse(responseText);
    } catch {
      data = { message: responseText };
    }
  }

  if (!response.ok) {
    // Attach status and response data to the error for handlers that need specific API failures.
    const error = new Error(data.message || data.detail || `Request failed with status ${response.status}`);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

const api = {
  // Short HTTP method helpers keep endpoint calls consistent throughout the frontend.
  get: (endpoint, options = {}) => request(endpoint, { ...options, method: 'GET' }),
  post: (endpoint, body, options = {}) =>
    request(endpoint, { ...options, method: 'POST', body: JSON.stringify(body) }),
  put: (endpoint, body, options = {}) =>
    request(endpoint, { ...options, method: 'PUT', body: JSON.stringify(body) }),
  patch: (endpoint, body = {}, options = {}) =>
    request(endpoint, { ...options, method: 'PATCH', body: JSON.stringify(body) }),
  delete: (endpoint, options = {}) => request(endpoint, { ...options, method: 'DELETE' }),
  upload: async (endpoint, formData, options = {}) => {
    const token = localStorage.getItem('ad_token');
    const { timeoutMs, signal, ...fetchOptions } = options;
    const { response, responseText: text } = await withRequestTimeout(
      timeoutMs,
      async (requestSignal) => {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
          ...fetchOptions,
          method: 'POST',
          headers: {
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
            ...options.headers,
          },
          body: formData,
          ...(requestSignal ? { signal: requestSignal } : {}),
        });
        return { response, responseText: await response.text() };
      },
      signal,
    );
    let data = {};
    if (text) {
      try { data = JSON.parse(text); } catch { data = { message: text }; }
    }
    if (!response.ok) {
      const error = new Error(data.message || `Request failed with status ${response.status}`);
      error.status = response.status;
      error.data = data;
      throw error;
    }
    return data;
  },
};

export default api;
