import { apiRequest } from './api';

export const caseService = {
  async createCase(caseData) {
    return await apiRequest('/api/v1/cases', {
      method: 'POST',
      body: caseData,
    });
  },

  async listCases(params = {}) {
    const query = new URLSearchParams();
    if (params.status) query.append('status', params.status);
    if (params.limit) query.append('limit', params.limit);
    if (params.offset) query.append('offset', params.offset);
    const qs = query.toString();
    return await apiRequest(`/api/v1/cases${qs ? '?' + qs : ''}`);
  },

  async getCase(caseId) {
    return await apiRequest(`/api/v1/cases/${caseId}`);
  },

  async updateCaseStatus(caseId, updateData) {
    return await apiRequest(`/api/v1/cases/${caseId}/status`, {
      method: 'PATCH',
      body: updateData,
    });
  },

  async analyzeUnified(formData) {
    return await apiRequest('/api/v1/cases/analyze', {
      method: 'POST',
      body: formData,
      isFormData: true,
      timeout: 60000,
    });
  },
};
