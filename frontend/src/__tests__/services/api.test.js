import { describe, it, expect, beforeEach, vi } from 'vitest';
import { apiRequest, setAuthToken, getAuthToken, generateRequestId } from '../../services/api';

describe('API Client Service', () => {
  beforeEach(() => {
    setAuthToken(null);
    vi.restoreAllMocks();
  });

  it('manages auth token in memory correctly', () => {
    expect(getAuthToken()).toBeNull();
    setAuthToken('test-jwt-token');
    expect(getAuthToken()).toBe('test-jwt-token');
    setAuthToken(null);
    expect(getAuthToken()).toBeNull();
  });

  it('generates non-empty request IDs with correlation prefix', () => {
    const reqId = generateRequestId();
    expect(reqId).toMatch(/^req-/);
  });

  it('injects Authorization Bearer header into outgoing requests', async () => {
    setAuthToken('mock-bearer-token');
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      headers: { get: () => 'application/json' },
      json: async () => ({ status: 'success', data: { test: true } }),
    });
    global.fetch = mockFetch;

    const data = await apiRequest('/api/v1/test');
    expect(mockFetch).toHaveBeenCalled();
    const callHeaders = mockFetch.mock.calls[0][1].headers;
    expect(callHeaders['Authorization']).toBe('Bearer mock-bearer-token');
    expect(callHeaders['X-Request-ID']).toBeDefined();
    expect(data.data.test).toBe(true);
  });

  it('normalizes error responses with structured status codes and messages', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      headers: { get: () => 'application/json' },
      json: async () => ({
        status: 'error',
        error: { code: 'NOT_FOUND', message: 'Case not found', request_id: 'req-123' },
      }),
    });

    await expect(apiRequest('/api/v1/cases/unknown')).rejects.toThrow('Case not found');
  });
});
