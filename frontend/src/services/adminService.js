import { apiRequest } from './api';

export const adminService = {
  async getAuditLogs(params = {}) {
    const query = new URLSearchParams();
    if (params.action) query.append('action', params.action);
    if (params.resource) query.append('resource', params.resource);
    if (params.limit) query.append('limit', params.limit);
    if (params.offset) query.append('offset', params.offset);
    const qs = query.toString();
    return await apiRequest(`/api/v1/audit/logs${qs ? '?' + qs : ''}`);
  },

  async getHealth() {
    return await apiRequest('/health');
  },

  async getReadiness() {
    return await apiRequest('/health/ready');
  },
};
