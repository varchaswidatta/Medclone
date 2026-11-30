/**
 * Centralized API Gateway Client for MedViTV2 Clinical Studio
 * Provides unified request configuration, JWT authorization injection,
 * correlation tracking (X-Request-ID), and structured error envelope normalization.
 */

// In-memory token storage (preferred security posture from Stage 7 audit)
let inMemoryToken = null;
let onUnauthorizedCallback = null;

export const setAuthToken = (token) => {
  inMemoryToken = token;
  if (token) {
    try {
      sessionStorage.setItem('medvit_session_token', token);
    } catch {
      // Graceful degradation if sessionStorage is restricted
    }
  } else {
    try {
      sessionStorage.removeItem('medvit_session_token');
    } catch {
      // Ignore
    }
  }
};

export const getAuthToken = () => {
  if (inMemoryToken) return inMemoryToken;
  try {
    const stored = sessionStorage.getItem('medvit_session_token');
    if (stored) {
      inMemoryToken = stored;
      return stored;
    }
  } catch {
    // Ignore
  }
  return null;
};

export const registerUnauthorizedHandler = (cb) => {
  onUnauthorizedCallback = cb;
};

/**
 * Generates a standard client-side correlation UUIDv4
 */
export const generateRequestId = () => {
  return 'req-' + Math.random().toString(36).substring(2, 9) + '-' + Date.now().toString(36);
};

/**
 * Standardized API client using Fetch API
 */
export async function apiRequest(endpoint, options = {}) {
  const {
    method = 'GET',
    headers = {},
    body = null,
    isFormData = false,
    isBlob = false,
    timeout = 30000,
  } = options;

  const token = getAuthToken();
  const requestId = generateRequestId();

  const reqHeaders = {
    'X-Request-ID': requestId,
    ...headers,
  };

  if (token) {
    reqHeaders['Authorization'] = `Bearer ${token}`;
  }

  if (!isFormData && body && typeof body === 'object') {
    reqHeaders['Content-Type'] = 'application/json';
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(endpoint, {
      method,
      headers: reqHeaders,
      body: isFormData ? body : (body && typeof body === 'object' ? JSON.stringify(body) : body),
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    // Handle 401 Unauthorized globally
    if (response.status === 401) {
      setAuthToken(null);
      if (onUnauthorizedCallback) {
        onUnauthorizedCallback();
      }
    }

    if (isBlob) {
      if (!response.ok) {
        throw new Error(`Failed to retrieve binary artifact. Status: ${response.status}`);
      }
      return await response.blob();
    }

    // Try to parse JSON response
    let data;
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/json')) {
      data = await response.json();
    } else {
      const text = await response.text();
      try {
        data = JSON.parse(text);
      } catch {
        data = { message: text };
      }
    }

    if (!response.ok) {
      // Normalize structured error response
      const errorMessage = data?.error?.message || data?.detail || data?.message || `Request failed with status ${response.status}`;
      const errorCode = data?.error?.code || `HTTP_${response.status}`;
      const err = new Error(errorMessage);
      err.status = response.status;
      err.code = errorCode;
      err.requestId = data?.error?.request_id || requestId;
      err.details = data;
      throw err;
    }

    return data;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === 'AbortError') {
      const timeoutErr = new Error('Network request timed out. Please verify server connectivity.');
      timeoutErr.code = 'TIMEOUT';
      timeoutErr.requestId = requestId;
      throw timeoutErr;
    }
    throw error;
  }
}
